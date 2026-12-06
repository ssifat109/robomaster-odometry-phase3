"""Visible, read-only trial log window for the screen recording."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter.scrolledtext import ScrolledText


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log_file")
    ap.add_argument("--title", default="RoboMaster Phase 5 Command Panel")
    args = ap.parse_args()
    path = Path(args.log_file)
    root = tk.Tk()
    root.title(args.title)
    root.geometry("1500x850")
    root.configure(bg="#171521")
    header = tk.Label(root, text="ROBOMASTER PHASE 5  |  THREE-TAG RANGE + BEARING",
                      fg="#f6f3ff", bg="#171521", font=("Consolas", 24, "bold"), pady=18)
    header.pack(fill="x")
    status = tk.Label(root, text="Waiting for session log...", fg="#f4b95c", bg="#171521",
                      font=("Consolas", 16), pady=8)
    status.pack(fill="x")
    body = ScrolledText(root, bg="#251b30", fg="#f2ecf5", insertbackground="white",
                        font=("Consolas", 18), wrap="word", relief="flat")
    body.pack(fill="both", expand=True, padx=24, pady=(10, 24))
    body.insert("end", "Camera: AprilTag 36h11 IDs 1/2/3 | Processing: 15 fps\n")
    body.insert("end", "Range source: manual tape fallback (no ToF module installed)\n\n")
    body.configure(state="disabled")
    last_text = ""

    def refresh():
        nonlocal last_text
        try:
            content = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        except OSError:
            content = ""
        if content != last_text:
            delta = content[len(last_text):] if content.startswith(last_text) else content
            body.configure(state="normal")
            body.insert("end", delta)
            body.see("end")
            body.configure(state="disabled")
            last_text = content
            latest = [line.strip() for line in content.splitlines() if line.strip()]
            if latest:
                status.configure(text=latest[-1][:100])
        root.after(150, refresh)

    refresh()
    root.mainloop()


if __name__ == "__main__":
    main()
