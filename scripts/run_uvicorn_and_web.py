"""
Run the local dev stack: the FastAPI backend (uvicorn) and the SvelteKit
frontend (apps/web's `npm run dev`) together, in one foreground command.

Usage:
    uv run python -m scripts.run_uvicorn_and_web

Ctrl+C stops both.

Deliberately NOT part of scripts/verify.py's "all" suite, same reason
verify_identity_vertical.py isn't (see that script's own header comment):
every entry in verify.py's VERIFICATIONS list is a one-shot check —
`scripts/common.py`'s `run_command` calls `subprocess.run(...)`, which
blocks until the process *exits*. A dev server never exits on its own,
so wiring one into that suite would hang the whole thing forever on that
one step. This is a launcher, not a verifier — it belongs in its own
script, run on demand, not folded into the pass/fail gate.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
from pathlib import Path

from scripts.common import print_header
from scripts.constants import BRIGHT_GREEN, BRIGHT_MAGENTA, RESET

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = REPO_ROOT / "apps" / "web"

API_COMMAND = ["uv", "run", "uvicorn", "apps.api.main:app", "--reload"]
WEB_COMMAND = ["npm", "run", "dev"]

API_LABEL = f"{BRIGHT_MAGENTA}[api]{RESET}"
WEB_LABEL = f"{BRIGHT_GREEN}[web]{RESET}"


def _require_on_path(executable: str) -> None:
    if shutil.which(executable) is None:
        print(
            f"'{executable}' was not found on PATH. Is it installed?", file=sys.stderr
        )
        sys.exit(1)


def _stream_output(process: subprocess.Popen[bytes], label: str) -> None:
    """Print every line a subprocess writes, prefixed with its label.

    Runs on its own thread — one per process. Reading two subprocesses'
    stdout sequentially (one after another) would block on whichever one
    is quieter, starving the other's output from ever appearing live;
    a thread each lets both stream concurrently.
    """
    assert process.stdout is not None
    for raw_line in process.stdout:
        print(f"{label} {raw_line.decode(errors='replace').rstrip()}")


def main() -> None:
    _require_on_path("uv")
    _require_on_path("npm")

    if not (WEB_DIR / "node_modules").exists():
        print(
            f"{WEB_DIR}/node_modules is missing — run `npm install` in "
            "apps/web/ first (see Batch-26).",
            file=sys.stderr,
        )
        sys.exit(1)

    print_header("AstroLearn AI — Dev Stack (API + Web)")
    print("API  -> http://localhost:8000")
    print("Web  -> http://localhost:5173")
    print("Press Ctrl+C to stop both.\n")

    api_process = subprocess.Popen(
        API_COMMAND,
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    web_process = subprocess.Popen(
        WEB_COMMAND,
        cwd=WEB_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    api_thread = threading.Thread(
        target=_stream_output, args=(api_process, API_LABEL), daemon=True
    )
    web_thread = threading.Thread(
        target=_stream_output, args=(web_process, WEB_LABEL), daemon=True
    )
    api_thread.start()
    web_thread.start()

    try:
        # Poll rather than a blocking wait() on either process alone — if
        # one crashes, this notices and stops waiting instead of hanging
        # while the other keeps running unattended and unwatched.
        while api_process.poll() is None and web_process.poll() is None:
            api_thread.join(timeout=0.5)
            web_thread.join(timeout=0.5)
    except KeyboardInterrupt:
        print("\nStopping both servers...")
    finally:
        for process in (api_process, web_process):
            if process.poll() is None:
                process.terminate()
        for process in (api_process, web_process):
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
