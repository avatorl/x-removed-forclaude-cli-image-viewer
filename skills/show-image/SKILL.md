---
name: show-image
description: Show an image to the user in a Windows Terminal side pane, because Claude Code cannot draw images in the chat. Use when Claude has made or changed an image the user should look at (chart, plot, rendered page or design, edited photo, diagram, result screenshot) and wants them to review, confirm or choose; when the user asks to see, show, view or display an image file; or when the user asks to open, close or clear the image pane. Pasted images are shown automatically, so not for those.
allowed-tools: Bash(python "${CLAUDE_PLUGIN_ROOT}/show_image.py":*)
---

# Show images in the side pane

Claude Code cannot display images in the chat. This plugin shows them in a narrow
Windows Terminal pane next to Claude: up to 9 images, newest on top as #1. The colour of
each image's caption (`[#] name`) shows how it got there: green for images the user
pasted (added by the plugin's hook), blue for every image Claude shows.

## Decide whether to show an image

Show it when the user needs their own eyes on it:

- You created or changed an image and want the user to check it before you continue
  ("Does this chart look right?", "Here is the new logo, OK?").
- You want the user to choose between images (show each; the preferred or first one last).
- The user asks to see an image file ("show me screenshot.png", "what does out.png look like?").
- A result is easier to judge by looking than by your description (a rendered page, a plot).

Do NOT show it when:

- The user pasted it. The plugin's hook already showed it, with a green caption.
- It was only an input to your own work: a screenshot you took to check a page, an image you
  read to analyse, intermediate files, test fixtures, icons found while searching.
- It is already in the pane and nothing changed. Show it again only if the user asks.

When unsure, show only the final result, not every step.

## Commands

Run with the Bash tool, exactly as written, with the image path in double quotes:

| Situation | Command |
|---|---|
| Show an image (for review, a choice, or because the user asked to see it) | `python "${CLAUDE_PLUGIN_ROOT}/show_image.py" "<path>" --source agent` |
| Open the pane with the current images | `python "${CLAUDE_PLUGIN_ROOT}/show_image.py" --open` |
| Close the pane | `python "${CLAUDE_PLUGIN_ROOT}/show_image.py" --close` |
| Remove all images | `python "${CLAUDE_PLUGIN_ROOT}/show_image.py" --clear` |

- Always use `--source agent`, also when the user asked to see a file. `--source user`
  (green) is only for pasted images; the hook adds those.
- The image must be a file on disk (PNG, JPEG, GIF, BMP, WebP, TIFF, ICO). If it exists only in
  a tool result, save it to a file first. For SVG or PDF, render it to PNG first.
- Showing an image that is already in the pane moves it to #1, so a repeat run is harmless.
- Several images: one command per image. The one to look at first goes last, so it is #1.
- Options, only if the user asks: `--size 0.3` (pane width as a fraction of the window),
  `--max-width` / `--max-height` (pixels), `--window` (separate window instead of a pane).

## After showing

Tell the user in one line what to look at, then ask your question if you have one:
"Shown as #1 in the side pane: check that the legend colours match the bars."
Do not explain the pane, its keys or the command unless asked.

## If something goes wrong

The script prints one line. Report it to the user in one line, and retry at most once.

| Message | What to tell the user |
|---|---|
| `Pillow is required` | Run `pip install pillow`. |
| `the viewer pane did not start` | The image was saved. The pane needs Windows Terminal, and PowerShell must be allowed to run scripts. `--open` tries again. |
| `file not found` / `cannot open ... as an image` | Check the path or the file type. |
| `Windows Terminal (wt.exe) not found` | The plugin only works in Windows Terminal on Windows. |

If a pasted image did not appear, check `%TEMP%\claude-show-image\hook.log`. If the message
gives the pasted file's path, show it with `--source user`, since the user pasted it.

## Pane keys (only to answer questions)

Up/Down or mouse wheel: scroll. PgDn / PgUp or Space / B: scroll three. Home / End: first / last.
1-9: open that image in the default image viewer. Ctrl+Click a name: open the file.
Ctrl+C in the pane, or asking Claude: close the pane.
