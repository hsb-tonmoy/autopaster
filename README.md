# AutoPaster

Simple Tkinter GUI that lets you type any string into remote consoles that do not support clipboard paste. AutoPaster shells out to `ydotool` so the keystrokes show up anywhere in KDE Plasma on Wayland (VNC windows, browser-based KVM consoles, etc.).

> **Why ydotool?**  
> Plasma/Wayland intentionally blocks regular apps from synthesizing key events. `ydotool` works by talking to the kernel's `uinput` interface, which is the only reliable way to generate keys for every window.

## Requirements

1. [`uv`](https://github.com/astral-sh/uv) for dependency/runtime management.
2. `tk` system package (already present on most Arch installs).
3. `ydotool` and its daemon with permission to access `/dev/uinput`.

Install and prepare `ydotool` on Arch:

```bash
sudo pacman -S ydotool
# ydotool ships only a *user* service, so enable it for your session:
systemctl --user daemon-reload
systemctl --user enable --now ydotool.service
# Optional: keep it running without an active graphical login
sudo loginctl enable-linger "$USER"

sudo gpasswd --add "$USER" input
# Log out/in (or run `newgrp input`) so the new group applies.
sudo setcap 'cap_uinput,cap_sys_nice=eip' /usr/bin/ydotool
```

> Tip: If you prefer to run `ydotoold` as root instead, start it manually via
> `sudo /usr/bin/ydotoold --socket /run/ydotoold/uinput.socket` and skip the
> `systemctl --user` steps above.

Test it quickly:

```bash
ydotool type "hello from ydotool"
```

If that types into the focused window, AutoPaster will work too.

## Setup & Run

```bash
cd /home/sirdarknight/Documents/autopaster
uv sync            # installs stdlib shims; no extra deps needed
uv run python main.py
```

The GUI can also be started with `uv run autopaster` after adding a console script entry, but launching `main.py` directly keeps things simple.

## Using AutoPaster

- Type or paste your secret into the text box.  
- Optional toggles:
  - **Append newline** – includes a trailing Enter (good for password prompts that auto-submit).  
  - **Clear after typing** – wipes the buffer once keystrokes are sent.
- Adjust the `Key delay (ms)` if a device needs slower typing.
- Set a `Focus delay (ms)` (default 400) to give yourself time to Alt+Tab to the remote window after hitting **Type text**. Without a delay the first keystroke lands in the AutoPaster window.
- Press **Type text** (or hit `Ctrl+Enter`). Switch focus to the remote window before the countdown ends so every key goes where you expect.

Status updates show at the bottom. Any `ydotool` errors (missing binary, permission denied, daemon not running) pop up as a dialog.

## Troubleshooting

- `ydotool not found`: verify the path in the GUI or set it explicitly (e.g. `/usr/bin/ydotool`).  
- `Permission denied` or `Failed to open uinput`: ensure `ydotoold` is running and your user is in the `input` group or run the app with elevated privileges.  
- Nothing happens on Wayland: confirm the test command above works; Plasma does not allow other input-synthesis APIs.

Happy remote typing!
