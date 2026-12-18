"""Claude Code UserPromptSubmit hook: show images the user pastes in the viewer pane.

The prompt only carries a placeholder such as "[Image #15]"; Claude Code keeps the pasted
file at %TEMP%\\claude\\<id>\\<session_id>\\images\\15.<ext>. This hook maps each placeholder
to its file and adds it to the pane with --source user.

Images the agent works with are NOT shown automatically: the agent runs show_image.py
itself, only for images it wants the user to review (see SKILL.md).

Runs as an async hook, so it never delays Claude. It prints nothing (a UserPromptSubmit
hook's stdout would be added to the prompt), always exits 0, and logs one line per image
to %TEMP%\\claude-show-image\\hook.log (file names only, never prompt text).

Standard library only; show_image.py does the image work.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOW = HERE / "show_image.py"
ROOT = Path(tempfile.gettempdir()) / "claude-show-image"    # shared folder; stacks are per pane
LOG = ROOT / "hook.log"
CLAUDE_TMP = Path(tempfile.gettempdir()) / "claude"     # where Claude Code keeps pastes

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".ico"}
PASTE_WAIT = 3.0                                         # seconds to wait for the file
PLACEHOLDER = re.compile(r"\[Image #(\d{1,4})\]")
SESSION_ID = re.compile(r"^[0-9A-Za-z-]{8,64}$")         # also keeps the glob pattern safe


def log(msg: str) -> None:
    """Append one line to hook.log, rotating it at 256 KB."""
    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        if LOG.exists() and LOG.stat().st_size > 256 * 1024:
            LOG.replace(LOG.with_suffix(".old.log"))
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except OSError:
        pass


def find_paste(session_id: str, number: str) -> Path | None:
    """Locate pasted image N of this session, waiting briefly in case it is still being written."""
    deadline = time.monotonic() + PASTE_WAIT
    while True:
        files = [p for p in CLAUDE_TMP.glob(f"*/{session_id}/images/{number}.*")
                 if p.suffix.lower() in IMAGE_EXTS and p.is_file()]
        if files:
            return max(files, key=lambda p: p.stat().st_mtime)
        if time.monotonic() > deadline:
            return None
        time.sleep(0.2)


def show(path: Path) -> None:
    """Add one image via show_image.py (its own interpreter run, with user site-packages for Pillow)."""
    try:
        r = subprocess.run([sys.executable, str(SHOW), str(path), "--source", "user"],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        lines = (r.stdout or r.stderr).strip().splitlines()
        log(f"paste {path.name}: {lines[-1] if lines else r.returncode}")
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"paste {path.name}: failed ({exc.__class__.__name__})")


def main() -> None:
    # The hook payload arrives as JSON on stdin; only the prompt text and session id are used.
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    if not isinstance(data, dict) or data.get("hook_event_name") != "UserPromptSubmit":
        return
    numbers = list(dict.fromkeys(PLACEHOLDER.findall(str(data.get("prompt") or ""))))
    if not numbers:
        return
    session_id = str(data.get("session_id") or "")
    if not SESSION_ID.match(session_id):
        log("paste: no usable session id")
        return
    for n in numbers:                 # in order, so the last pasted image ends up as #1
        path = find_paste(session_id, n)
        if path:
            show(path)
        else:
            log(f"paste: image #{n} not found on disk")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:          # a hook must never break the session
        log(f"error {exc.__class__.__name__}: {exc}")
    sys.exit(0)
