from __future__ import annotations

import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Optional

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError as exc:  # pragma: no cover - tkinter is part of stdlib but may be missing
    raise SystemExit(
        "tkinter is required for autopaster. On Arch install it via 'sudo pacman -S tk'."
    ) from exc


@dataclass
class TypingJob:
    text: str
    append_newline: bool
    clear_afterwards: bool
    key_delay: int
    focus_delay_ms: int
    ydotool_path: str

    def normalized_text(self) -> str:
        payload = self.text.rstrip("\n")
        if self.append_newline:
            payload += "\n"
        return payload

    def build_command(self) -> list[str]:
        cmd = [self.ydotool_path, "type"]
        if self.key_delay > 0:
            cmd += ["--key-delay", str(self.key_delay)]
        cmd += ["--file", "-"]
        return cmd


class AutoPasterApp(ttk.Frame):
    def __init__(self, master: tk.Tk):
        super().__init__(master, padding=16)
        self.master = master
        self.master.title("AutoPaster")
        self.master.geometry("520x360")
        self.master.minsize(460, 320)
        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)
        self.grid(sticky="nsew")

        self.append_newline = tk.BooleanVar(value=False)
        self.clear_after = tk.BooleanVar(value=False)
        self.key_delay = tk.IntVar(value=15)
        self.focus_delay = tk.IntVar(value=1000)
        self.ydotool_path = tk.StringVar(value=self._default_ydotool())
        self.status_var = tk.StringVar(value="Ready")

        self._build_layout()
        self.master.bind("<Control-Return>", self._trigger_type_event)

    def _build_layout(self) -> None:
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        heading = ttk.Label(
            self,
            text="Enter the text you want AutoPaster to type below:",
            font=("TkDefaultFont", 11, "bold"),
        )
        heading.grid(row=0, column=0, sticky="w")

        self.text_area = tk.Text(self, wrap="word", height=8)
        self.text_area.grid(row=1, column=0, sticky="nsew", pady=(8, 12))

        controls = ttk.Frame(self)
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        controls.columnconfigure(1, weight=1)

        ttk.Label(controls, text="ydotool path:").grid(row=0, column=0, sticky="w")
        y_entry = ttk.Entry(controls, textvariable=self.ydotool_path)
        y_entry.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        delay_frame = ttk.Frame(controls)
        delay_frame.grid(row=0, column=2, padx=(16, 0))
        ttk.Label(delay_frame, text="Key delay (ms):").grid(row=0, column=0, sticky="e")
        ttk.Spinbox(
            delay_frame,
            from_=0,
            to=1000,
            width=5,
            textvariable=self.key_delay,
        ).grid(row=0, column=1, padx=(6, 0))

        focus_frame = ttk.Frame(controls)
        focus_frame.grid(row=0, column=3, padx=(16, 0))
        ttk.Label(focus_frame, text="Focus delay (ms):").grid(row=0, column=0, sticky="e")
        ttk.Spinbox(
            focus_frame,
            from_=0,
            to=5000,
            width=5,
            textvariable=self.focus_delay,
        ).grid(row=0, column=1, padx=(6, 0))

        options = ttk.Frame(self)
        options.grid(row=3, column=0, sticky="w")
        ttk.Checkbutton(
            options,
            text="Append newline",
            variable=self.append_newline,
        ).grid(row=0, column=0, padx=(0, 12))
        ttk.Checkbutton(
            options,
            text="Clear after typing",
            variable=self.clear_after,
        ).grid(row=0, column=1)

        button_frame = ttk.Frame(self)
        button_frame.grid(row=4, column=0, pady=(16, 8), sticky="ew")
        button_frame.columnconfigure(1, weight=1)
        ttk.Button(
            button_frame,
            text="Type text (Ctrl+Enter)",
            command=self.trigger_typing,
        ).grid(row=0, column=0, sticky="w")
        ttk.Button(
            button_frame,
            text="Quit",
            command=self.master.destroy,
        ).grid(row=0, column=2, sticky="e")

        status_bar = ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.grid(row=5, column=0, sticky="ew")

    def _default_ydotool(self) -> str:
        path = shutil.which("ydotool")
        return path or "ydotool"

    def _trigger_type_event(self, event: tk.Event) -> None:
        self.trigger_typing()

    def trigger_typing(self) -> None:
        job = self._collect_job()
        if not job:
            return
        if job.focus_delay_ms > 0:
            self._set_status(f"Waiting {job.focus_delay_ms} ms before typing…")
        else:
            self._set_status("Sending keystrokes via ydotool…")
        threading.Thread(target=self._run_job, args=(job,), daemon=True).start()

    def _collect_job(self) -> Optional[TypingJob]:
        text = self.text_area.get("1.0", "end")
        if not text.strip():
            messagebox.showinfo("AutoPaster", "Nothing to type — please enter some text first.")
            return None
        ydotool_path = self.ydotool_path.get().strip() or "ydotool"
        return TypingJob(
            text=text,
            append_newline=self.append_newline.get(),
            clear_afterwards=self.clear_after.get(),
            key_delay=max(0, self.key_delay.get()),
            focus_delay_ms=max(0, self.focus_delay.get()),
            ydotool_path=ydotool_path,
        )

    def _run_job(self, job: TypingJob) -> None:
        if job.focus_delay_ms > 0:
            time.sleep(job.focus_delay_ms / 1000)
            self._set_status("Sending keystrokes via ydotool…")
        try:
            subprocess.run(
                job.build_command(),
                input=job.normalized_text(),
                text=True,
                check=True,
            )
        except FileNotFoundError:
            self._report_error(
                "ydotool not found.\n"
                "Install it (e.g. 'sudo pacman -S ydotool') and ensure the path above is correct."
            )
            return
        except subprocess.CalledProcessError as exc:
            self._report_error(f"ydotool failed: {exc}")
            return

        self._on_success(job)

    def _report_error(self, message: str) -> None:
        self.master.after(
            0,
            lambda: (
                self._set_status("Error — see dialog."),
                messagebox.showerror("AutoPaster", message),
            ),
        )

    def _on_success(self, job: TypingJob) -> None:
        def notify_success() -> None:
            if job.clear_afterwards:
                self.text_area.delete("1.0", "end")
            self._set_status("Keystrokes delivered ✓")

        self.master.after(0, notify_success)

    def _set_status(self, text: str) -> None:
        if threading.current_thread() is threading.main_thread():
            self.status_var.set(text)
        else:
            self.master.after(0, lambda: self.status_var.set(text))


def main() -> None:
    root = tk.Tk()
    app = AutoPasterApp(root)
    app.mainloop()


if __name__ == "__main__":
    main()
