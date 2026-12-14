from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SKILLS = {"ruff", "ty", "uv"}
SERVER_START_TIMEOUT = 60.0
DISCOVERY_TIMEOUT = 60.0
LISTENING = re.compile(r"server listening on (http://\S+)")


def snapshot(root: Path) -> dict[str, bytes]:
    """Capture every file below a directory for later mutation detection.

    Args:
        root (Path): Directory whose descendant files should be recorded.

    Returns:
        dict[str, bytes]: Mapping from each relative file path to its exact byte
        content. Comparing two snapshots detects added, removed, or modified
        files, including files ignored by Git.
    """
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def start_server(env: dict[str, str], cwd: Path) -> tuple[subprocess.Popen[str], str]:
    """Start a private OpenCode server and wait for its listening address.

    Args:
        env (dict[str, str]): Environment for the server, including its
            password and isolated home and configuration directories.
        cwd (Path): Working directory for the server process.

    Returns:
        tuple[subprocess.Popen[str], str]: The running server process and the
        base URL it reported. The caller must terminate the process.

    Raises:
        RuntimeError: The server exited or did not report an address in time.
    """
    process = subprocess.Popen(
        ["opencode", "serve", "--hostname", "127.0.0.1", "--port", "0"],
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    found: list[str] = []
    output: list[str] = []
    ready = threading.Event()

    def read() -> None:
        # The reader keeps draining output after the address appears so the
        # server can never block on a full pipe during discovery.
        assert process.stdout is not None
        for line in process.stdout:
            output.append(line)
            if not found and (match := LISTENING.search(line)):
                found.append(match.group(1))
                ready.set()
        ready.set()

    threading.Thread(target=read, daemon=True).start()
    if not ready.wait(SERVER_START_TIMEOUT) or not found:
        process.kill()
        raise RuntimeError("OpenCode server did not start:\n" + "".join(output))
    return process, found[0]


def list_skills(env: dict[str, str], url: str, directory: Path) -> list[dict]:
    """Return the skills the server has discovered for one directory.

    Args:
        env (dict[str, str]): Environment holding the server password.
        url (str): Base URL of the running OpenCode server.
        directory (Path): Project directory whose skills should be listed.

    Returns:
        list[dict]: The `Skill.Info` records from the `skill.list` operation.

    Raises:
        RuntimeError: The request failed or returned invalid JSON.
    """
    result = subprocess.run(
        [
            "opencode",
            "api",
            "--server",
            url,
            "skill.list",
            "--param",
            f"location[directory]={directory}",
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"skill.list failed:\n{result.stdout}{result.stderr}")
    try:
        return json.loads(result.stdout)["data"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise RuntimeError(f"skill.list returned invalid JSON: {error}") from error


def main() -> int:
    """Verify that OpenCode discovers all skills without changing their source.

    A temporary copy of the skills is registered through a project
    `opencode.json`, with home and configuration directories isolated so user
    skills cannot interfere. A private OpenCode server is queried until its
    background discovery reports the expected skills, and each discovered path
    is compared with the expected SKILL.md. File snapshots ensure discovery does
    not write into the configured skill source.

    Args:
        None.

    Returns:
        int: Process exit code. Returns 0 when all expected skills are discovered
        at the correct paths without file mutations, or 1 otherwise.
    """
    # Use a disposable copy so this test can detect all filesystem mutations
    # without touching or relying on the state of the developer's checkout.
    with tempfile.TemporaryDirectory(prefix="opencode-astral-skills-") as directory:
        test_root = Path(directory).resolve()
        skill_root = test_root / "skills"
        project = test_root / "project"
        home = test_root / "home"
        shutil.copytree(ROOT / "skills", skill_root)
        project.mkdir()
        home.mkdir()
        # The documented top-level `skills` array registers only this copy.
        (project / "opencode.json").write_text(
            json.dumps({"skills": [str(skill_root)]}), encoding="utf-8"
        )
        before = snapshot(skill_root)

        env = os.environ.copy()
        env.update(
            {
                # An empty home hides user skills in ~/.claude/skills,
                # ~/.agents/skills, and ~/.config/opencode, so a same-named
                # user skill cannot mask a failure in the repository copy.
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_DATA_HOME": str(home / ".local" / "share"),
                "XDG_STATE_HOME": str(home / ".local" / "state"),
                "XDG_CACHE_HOME": str(home / ".cache"),
                "OPENCODE_PASSWORD": secrets.token_urlsafe(24),
            }
        )

        try:
            server, url = start_server(env, project)
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1

        try:
            # Discovery runs in the background after a directory is first
            # requested, so early responses can be incomplete. Poll until all
            # expected skills appear or the deadline passes.
            deadline = time.monotonic() + DISCOVERY_TIMEOUT
            while True:
                try:
                    skills = list_skills(env, url, project)
                except RuntimeError as error:
                    print(f"error: {error}", file=sys.stderr)
                    return 1
                by_id: dict[str, dict] = {item["id"]: item for item in skills}
                if EXPECTED_SKILLS <= by_id.keys() or time.monotonic() > deadline:
                    break
                time.sleep(1)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()

        errors = 0
        for name in sorted(EXPECTED_SKILLS):
            item = by_id.get(name)
            expected = (skill_root / name / "SKILL.md").resolve()
            if item is None:
                print(f"error: OpenCode did not discover {name}", file=sys.stderr)
                errors += 1
                continue
            if Path(item["path"]).resolve() != expected:
                print(
                    f"error: {name} resolved to {item['path']}, expected {expected}",
                    file=sys.stderr,
                )
                errors += 1

        if snapshot(skill_root) != before:
            print(
                "error: OpenCode discovery modified the configured skill source",
                file=sys.stderr,
            )
            errors += 1

    if errors:
        return 1

    print("OpenCode discovered uv, ruff, and ty from the configured skills path")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
