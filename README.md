# image-viewer

**See images while you work with Claude Code on Windows.**

![Claude Code on the left, the image-viewer pane on the right showing three photos Claude chose, with blue captions](docs/screenshot.png)

Claude Code can read images, but it can't show them to you in the terminal. This plugin
adds a narrow side pane to Windows Terminal where the images appear, right next to
your conversation:

- **Paste an image** into Claude Code and it appears in the pane.
- **Claude shows you its work** when it wants your opinion: a chart it made, a page it
  rendered, a picture it edited. Images Claude only looks at for itself stay hidden, so
  the pane shows what matters to you.
- **Ask to see any image file**: "show me `screenshot.png`".

Under each image you'll see its number and name, like `[1] photo.png`. The colour tells
you how it got there: **green** for images you pasted, **blue** for images Claude shows you. The pane keeps the
last 9 images, newest on top, and your typing stays in Claude's pane.

Nothing leaves your computer: no network access, no telemetry.

## What you need

- Windows 10 or 11 with **[Windows Terminal](https://aka.ms/terminal) 1.22 or newer**
- **Python 3.10+** (run as `python`) with the Pillow library: `pip install pillow`

## Install

In Claude Code, run:

```
/plugin marketplace add avatorl/forclaude-cli-image-viewer
/plugin install image-viewer@avatorl
```

Then restart Claude Code, or run `/reload-plugins`.

## Using it

Just paste images and talk to Claude as usual. You can also say:

- "show me `C:\pics\photo.jpg`"
- "close the image pane", "open the image pane", "clear the images"

In the pane:

| Do this | To |
|---|---|
| Mouse wheel, or ↑ ↓ | scroll through the images |
| PgDn / PgUp, or Space / B | jump three images down / up |
| Home / End | go to the first / last image |
| 1–9 | open that image full size in your image viewer |
| Ctrl+Click a name | open that image full size |
| Ctrl+C | close the pane (or ask Claude to close it) |

**Tip:** to scroll with the mouse wheel and then press 1–9 without clicking first, turn on
*focus follows mouse* in Windows Terminal: add `"focusFollowMouse": true` to its
`settings.json` (Settings → Open JSON file).

Running Claude in several windows or panes? Each one has its own image pane, and images
never mix between them.

## When something doesn't work

| Problem | Fix |
|---|---|
| "Pillow is required" | Run `pip install pillow` |
| A pasted image didn't appear | Look in `%TEMP%\claude-show-image\hook.log` |
| "the viewer pane did not start" | Run Claude Code inside Windows Terminal. If your company blocks PowerShell scripts, the pane cannot run. |
| The pane opened in another Windows Terminal window | A new pane opens in the window you used last. Close it with Ctrl+C, click into the right window and ask again. |
| Images overlap, or have gaps between them | Write the pixel height of one text line (for example `24`) to `%TEMP%\claude-show-image\cellh.txt` |
| Claude asks permission to run `show_image.py` | Allow it, or choose "don't ask again" |

**Limits:** Windows Terminal only. Images are shown small (up to 400 × 140 pixels, 64
colours). Use 1–9 to see the full image.

---

## Technical details

### How it works

Claude Code removes terminal graphics codes from command output, so images cannot be drawn
in the chat itself. The plugin draws them in a separate pane using **Sixel** graphics,
which Windows Terminal supports from version 1.22.

1. **Pasted images.** A `UserPromptSubmit` hook (`hook.py`, async) looks for `[Image #N]`
   in your prompt. Claude Code stores pasted files at
   `%TEMP%\claude\<id>\<session_id>\images\N.<ext>`; the hook finds the file and runs
   `show_image.py --source user`.
2. **Claude's images.** The `show-image` skill tells Claude when an image is worth
   showing (for review, confirmation or a choice) and when not. Claude runs
   `show_image.py --source agent` itself. There is deliberately no hook for images Claude
   reads, so the pane is not flooded with screenshots taken during work.
3. **The stack.** `show_image.py` shrinks the image with Pillow, encodes it as Sixel and
   stores it in `%TEMP%\claude-show-image\<WT_SESSION>\`, then updates `items.json`
   atomically under a lock file. `WT_SESSION` is the id Windows Terminal gives each pane;
   Claude Code, its hooks and its tools inherit it, which keeps sessions apart.
4. **The pane.** If that session's viewer is not running, the script opens one with
   `wt -w 0 split-pane ... ; move-focus left`, so typing stays in Claude's pane, and waits
   until the viewer reports its width. Images are shrunk to that width so none are cut off.
   `viewer.ps1` polls `items.json`, writes the Sixel data to the terminal and touches a
   `heartbeat` file every second so `show_image.py` knows it is running.

### Files

| File | Role |
|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `.claude-plugin/marketplace.json` | Lets this repository be added as a marketplace |
| `.claude-plugin/icon.png` | Plugin icon |
| `docs/screenshot.png` | Screenshot for this README |
| `hooks/hooks.json` | Registers `hook.py` for `UserPromptSubmit` |
| `hook.py` | Finds pasted images and adds them to the pane (standard library only) |
| `skills/show-image/SKILL.md` | Tells Claude when and how to show an image |
| `show_image.py` | Adds images to the stack; opens, closes and clears the pane |
| `viewer.ps1` | Runs inside the pane: draws the stack, handles keys |

Per-pane state in `%TEMP%\claude-show-image\<WT_SESSION>\`: `items.json`, `img_*.six`,
`heartbeat`, `geometry`, `launching`, `close.flag`, `lock`. Stacks of panes unused for
3 days are deleted automatically.

### Command line

```
python show_image.py <image> [--source user|agent]   add as #1 (an image already shown moves to #1)
python show_image.py --open | --close | --clear
options: --size 0.2  --max-width 400  --max-height 140  --window
```

Exit code 0 on success, 1 on error (one line on stderr), 2 on bad arguments.

### Security and safety

- Images are opened with Pillow's decompression-bomb protection; files over 50 MB are refused.
- File names are stripped of control and Unicode format characters (including bidi
  overrides) before they reach the terminal. Links are percent-encoded `file://` URIs.
- Keys 1–9 only hand files with an image extension to Windows' default handler.
- The viewer is a static script that takes its folders as parameters; no code is generated
  at run time. It runs with `-ExecutionPolicy Bypass` for that one process only.
- The hook prints nothing, always exits 0, and logs file names (never prompt text) to
  `%TEMP%\claude-show-image\hook.log`, rotated at 256 KB.
- After an image opens with 1–9, the viewer briefly simulates an Alt key press to return
  focus to Windows Terminal (Windows only allows a focus change after input). Create
  `%TEMP%\claude-show-image\focusback.off` to turn this off.

### Develop locally

```
claude plugin validate .
claude plugin marketplace add D:/path/to/forclaude-cli-image-viewer
claude plugin install image-viewer@avatorl
```

A plugin installed from a local folder runs from that folder: edits take effect at the next
session start or `/reload-plugins`. When you publish changes, bump `version` in
`.claude-plugin/plugin.json` so `claude plugin update` picks them up.

## License

[MIT](LICENSE)
