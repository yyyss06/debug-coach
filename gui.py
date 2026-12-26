import io
import os
import sys
import time
import contextlib
import tkinter as tk
from tkinter import scrolledtext, filedialog

from coach import check_and_report

BG = "#1e1e2e"
HEADER_BG = "#11111b"
FG = "#cdd6f4"
MUTED = "#9399b2"
ACCENT = "#89b4fa"
OK = "#a6e3a1"
ERR = "#f38ba8"
WARN = "#f9e2af"


def main():
    initial_file = sys.argv[1] if len(sys.argv) >= 2 else None
    if initial_file and not os.path.exists(initial_file):
        initial_file = None

    root = tk.Tk()
    root.title("DebugCoach C")
    root.geometry("500x320")
    root.configure(bg=BG)
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.85)
    root.overrideredirect(True)

    screen_w = root.winfo_screenwidth()
    x = max(0, screen_w - 500 - 40)
    root.geometry(f"500x320+{x}+60")

    state = {"file": initial_file, "last_sig": None}

    # 自定义标题栏
    header = tk.Frame(root, bg=HEADER_BG, height=36)
    header.pack(fill="x")
    header.pack_propagate(False)

    title = tk.Label(
        header, text="DebugCoach C", bg=HEADER_BG, fg=FG,
        font=("Microsoft YaHei UI", 11, "bold"),
    )
    title.pack(side="left", padx=(12, 0))

    close_btn = tk.Label(
        header, text="×", bg=HEADER_BG, fg=MUTED,
        font=("Microsoft YaHei UI", 13), cursor="hand2",
    )
    close_btn.pack(side="right", padx=10)
    close_btn.bind("<Button-1>", lambda e: root.destroy())
    close_btn.bind("<Enter>", lambda e: close_btn.config(fg=ERR))
    close_btn.bind("<Leave>", lambda e: close_btn.config(fg=MUTED))

    drag = {"x": 0, "y": 0}

    def start_drag(event):
        drag["x"] = event.x_root - root.winfo_x()
        drag["y"] = event.y_root - root.winfo_y()

    def do_drag(event):
        root.geometry(f"+{event.x_root - drag['x']}+{event.y_root - drag['y']}")

    for widget in (header, title):
        widget.bind("<ButtonPress-1>", start_drag)
        widget.bind("<B1-Motion>", do_drag)

    # 文件 + 状态
    info = tk.Frame(root, bg=BG)
    info.pack(fill="x", padx=12, pady=(8, 2))

    file_label = tk.Label(
        info,
        text=f"文件：{initial_file}" if initial_file else "文件：未选择（请点击“选择文件”）",
        bg=BG, fg=MUTED, anchor="w", font=("Microsoft YaHei UI", 8),
    )
    file_label.pack(anchor="w")

    row = tk.Frame(info, bg=BG)
    row.pack(fill="x", pady=(4, 0))

    status = tk.Label(
        row, text="请选择 .c 文件", bg=BG, fg=MUTED,
        font=("Microsoft YaHei UI", 8), anchor="w",
    )
    status.pack(side="left")

    check_btn = tk.Button(
        row, text="立即检查", command=lambda: check_now(),
        bg="#313244", fg=FG, activebackground=ACCENT,
        activeforeground=HEADER_BG, relief="flat", bd=0,
        padx=10, pady=3, font=("Microsoft YaHei UI", 8), cursor="hand2",
    )
    check_btn.pack(side="right")

    choose_btn = tk.Button(
        row, text="选择文件", command=lambda: choose_file(),
        bg="#313244", fg=FG, activebackground=ACCENT,
        activeforeground=HEADER_BG, relief="flat", bd=0,
        padx=10, pady=3, font=("Microsoft YaHei UI", 8), cursor="hand2",
    )
    choose_btn.pack(side="right", padx=(0, 6))

    text = scrolledtext.ScrolledText(
        root, wrap="word", bg="#181825", fg=FG,
        insertbackground=FG, relief="flat", bd=0,
        padx=12, pady=8, font=("Consolas", 9),
        spacing1=1, spacing3=1, height=8,
    )
    text.pack(fill="both", expand=True, padx=12, pady=(4, 10))

    for tag, color in (
        ("error", ERR), ("ok", OK), ("tip", ACCENT),
        ("saved", MUTED), ("warn", WARN),
    ):
        text.tag_configure(tag, foreground=color)

    def apply_tags():
        lines = text.get("1.0", "end-1c").splitlines()
        for idx, line in enumerate(lines, 1):
            tag = None
            if "没有发现语法错误" in line:
                tag = "ok"
            elif "错误/警告" in line or "级别：error" in line:
                tag = "error"
            elif "提示：" in line:
                tag = "tip"
            elif "报告已保存" in line:
                tag = "saved"
            elif "级别：warning" in line:
                tag = "warn"
            if tag:
                text.tag_add(tag, f"{idx}.0", f"{idx}.end")

    def check_now():
        path = state["file"]
        if not path:
            status.config(text="请先选择一个 .c 文件")
            return

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check_and_report(path)

        text.delete("1.0", tk.END)
        text.insert(tk.END, buf.getvalue())
        apply_tags()
        status.config(text=f"最近检查：{time.strftime('%H:%M:%S')} · 保存后自动刷新")

    def choose_file():
        path = filedialog.askopenfilename(
            title="选择要检测的 C 文件",
            filetypes=[("C 文件", "*.c"), ("所有文件", "*.*")],
        )
        if not path:
            return

        state["file"] = path
        state["last_sig"] = None
        file_label.config(text=f"文件：{path}")
        status.config(text="正在监视...")
        check_now()

    def poll():
        path = state["file"]
        if not path:
            root.after(1000, poll)
            return

        try:
            st = os.stat(path)
            sig = (st.st_mtime_ns, st.st_size)
        except FileNotFoundError:
            status.config(text="文件不存在")
            root.after(1000, poll)
            return
        except Exception as e:
            status.config(text=f"读取文件失败：{e}")
            root.after(1000, poll)
            return

        if state["last_sig"] is None or sig != state["last_sig"]:
            state["last_sig"] = sig
            try:
                check_now()
            except Exception as e:
                status.config(text=f"检查失败：{e}")

        root.after(1000, poll)

    root.bind("<Escape>", lambda e: root.destroy())

    poll()
    root.mainloop()


if __name__ == "__main__":
    main()