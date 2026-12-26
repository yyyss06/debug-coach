import io
import os
import sys
import time
import contextlib
import tkinter as tk
from tkinter import scrolledtext

from coach import check_and_report

# 配色
BG = "#1e1e2e"
HEADER_BG = "#11111b"
FG = "#cdd6f4"
MUTED = "#9399b2"
ACCENT = "#89b4fa"
OK = "#a6e3a1"
ERR = "#f38ba8"
WARN = "#f9e2af"


def main():
    if len(sys.argv) < 2:
        print("用法：python gui.py <文件.c>")
        sys.exit(1)

    c_file = sys.argv[1]
    if not os.path.exists(c_file):
        print(f"找不到文件：{c_file}")
        sys.exit(1)

    root = tk.Tk()
    root.title("DebugCoach C")
    root.geometry("660x430")
    root.minsize(500, 300)
    root.configure(bg=BG)
    root.attributes("-topmost", True)
    root.attributes("-alpha",0.70)
    # 顶部标题栏
    header = tk.Frame(root, bg=HEADER_BG)
    header.pack(fill="x")
    tk.Label(
        header, text="DebugCoach C", bg=HEADER_BG, fg=FG,
        font=("Microsoft YaHei UI", 13, "bold"),
    ).pack(side="left", padx=14, pady=10)
    tk.Label(
        header, text=f"文件：{c_file}", bg=HEADER_BG, fg=MUTED,
        font=("Microsoft YaHei UI", 9),
    ).pack(side="right", padx=14)

    # 状态栏 + 按钮
    bar = tk.Frame(root, bg=BG)
    bar.pack(fill="x", padx=14, pady=(10, 4))

    status = tk.Label(
        bar, text="正在监视...", bg=BG, fg=MUTED,
        font=("Microsoft YaHei UI", 9), anchor="w",
    )
    status.pack(side="left")

    btn = tk.Button(
        bar, text="立即检查", command=lambda: check_now(),
        bg="#313244", fg=FG, activebackground=ACCENT,
        activeforeground=HEADER_BG, relief="flat", bd=0,
        padx=12, pady=4, font=("Microsoft YaHei UI", 9),
        cursor="hand2",
    )
    btn.pack(side="right")

    # 输出文本区
    text = scrolledtext.ScrolledText(
        root, wrap="word", bg="#181825", fg=FG,
        insertbackground=FG, relief="flat", bd=0,
        padx=14, pady=10, font=("Consolas", 10),
        spacing1=2, spacing3=2,
    )
    text.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    text.tag_configure("error", foreground=ERR)
    text.tag_configure("ok", foreground=OK)
    text.tag_configure("tip", foreground=ACCENT)
    text.tag_configure("saved", foreground=MUTED)
    text.tag_configure("warn", foreground=WARN)

    last_mtime = {"value": None}

    def apply_tags():
        """按行给输出上色：错误红、通过绿、提示蓝。"""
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
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check_and_report(c_file)
        output = buf.getvalue()

        text.delete("1.0", tk.END)
        text.insert(tk.END, output)
        apply_tags()

        status.config(
            text=f"最近检查：{time.strftime('%H:%M:%S')} · 保存文件后自动刷新"
        )

    def poll():
        try:
            mtime = os.path.getmtime(c_file)
        except FileNotFoundError:
            status.config(text="文件不存在")
            root.after(1000, poll)
            return

        if last_mtime["value"] is None or mtime != last_mtime["value"]:
            last_mtime["value"] = mtime
            check_now()

        root.after(1000, poll)

    poll()
    root.mainloop()


if __name__ == "__main__":
    main()