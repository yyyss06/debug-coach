import subprocess
import sys
import re
import shutil
import json
import os
import time
from datetime import datetime

# ---------- 规则表：gcc 关键词 -> 中文提示 ----------
RULES = {
    "expected ',' or ';'": (
        "缺少分号或逗号",
        "检查出错行和上一行的末尾，是否少了 ; 或 ,"
    ),
    "expected ';'": (
        "缺少分号",
        "在这条语句的末尾补上 ;"
    ),
    "expected declaration or statement at end of input": (
        "大括号不匹配",
        "检查 { } 是否成对，文件或函数末尾可能少了 }"
    ),
    "undeclared": (
        "变量或函数未声明",
        "检查名字拼写、是否在使用前声明，以及作用域"
    ),
    "implicit declaration of function": (
        "函数没有声明",
        "可能缺少对应的 #include 头文件，或函数名拼写错误"
    ),
    "makes pointer from integer": (
        "指针和整数类型混用",
        "检查是否把整数赋给了指针，或漏了 & / *"
    ),
    "stray": (
        "出现了非法字符（可能是中文标点）",
        "检查是否输入了中文的 ；，（）“” 等全角符号，改成英文标点"
    ),
}

PATTERN = re.compile(r"^(.+?):(\d+):(\d+): (error|warning): (.+)$")

CHINESE_PUNCT = {
    "；": ";", "，": ",", "（": "(", "）": ")", "｛": "{", "｝": "}",
    "：": ":", "“": '"', "”": '"', "‘": "'", "’": "'", "　": " ",
}


def lookup_tip(msg):
    """根据 gcc 错误信息找中文类型和提示。"""
    for key, (t, s) in RULES.items():
        if key in msg:
            return t, s
    return "未收录的错误", "暂时没有对应的中文规则，请参考原文"


def check_and_report(c_file):
    """运行 gcc 检查、打印中文报告、保存 JSON，并返回 result。"""
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

    result = subprocess.run(
        ["gcc", "-fsyntax-only", c_file],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=creationflags,
    )
       #让.exe不再进行打开控制台的操作，避免了点开程序出现黑框的问题
    errors = []
    for text in result.stderr.splitlines():
        m = PATTERN.match(text)
        if m:
            file, line_no, col, level, msg = m.groups()
            errors.append((file, int(line_no), int(col), level, msg))

    if result.returncode == 0:
        print("没有发现语法错误")
    elif not errors:
        print("编译器返回了错误，但没有解析出具体条目，原始输出：")
        print(result.stderr)
    else:
        print(f"发现 {len(errors)} 个错误/警告：")
        for i, (file, line_no, col, level, msg) in enumerate(errors, 1):
            print(f"\n[{i}] 位置：{file} 第 {line_no} 行，第 {col} 列")
            print(f"    级别：{level}")
            tip_type, tip = lookup_tip(msg)
            print(f"    提示：{tip_type} —— {tip}")
            print(f"    原文：{msg}")

    # 保存 JSON 报告
    report_errors = []
    for (err_file, line_no, col, level, msg) in errors:
        tip_type, tip = lookup_tip(msg)
        report_errors.append({
            "file": err_file,
            "line": line_no,
            "column": col,
            "level": level,
            "message": msg,
            "tip_type": tip_type,
            "tip": tip,
        })

    os.makedirs("outputs", exist_ok=True)
    report = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "file": c_file,
        "returncode": result.returncode,
        "errors": report_errors,
        "stderr": result.stderr,
    }

    filename = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json"
    path = os.path.join("outputs", filename)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)

    print(f"报告已保存：{path}")
    return result


def main():
    if len(sys.argv) < 2:
        print("用法：python coach.py <文件.c> [--undo] [--watch]")
        sys.exit(1)

    c_file = sys.argv[1]

    # --undo：从备份恢复
    if len(sys.argv) >= 3 and sys.argv[2] == "--undo":
        try:
            shutil.copyfile(c_file + ".bak", c_file)
        except FileNotFoundError:
            print(f"没有找到备份文件：{c_file}.bak")
            sys.exit(1)
        print(f"已从备份恢复 {c_file}")
        sys.exit(0)

    # --watch：保存即自动检查
    if len(sys.argv) >= 3 and sys.argv[2] == "--watch":
        if not os.path.exists(c_file):
            print(f"找不到文件：{c_file}")
            sys.exit(1)

        print(f"正在监视 {c_file}，保存文件后自动检查；按 Ctrl+C 退出")
        last_mtime = 0

        try:
            while True:
                mtime = os.path.getmtime(c_file)
                if mtime != last_mtime:
                    last_mtime = mtime
                    print("\n=== 文件已变化，重新检查 ===")
                    check_and_report(c_file)
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n已停止监视")
        return

    # 读取源码，收集可自动修复的中文标点
    try:
        with open(c_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"找不到文件：{c_file}")
        sys.exit(1)

    fixes = []
    for lineno, line in enumerate(lines, 1):
        for cn, en in CHINESE_PUNCT.items():
            if cn in line:
                fixes.append((lineno, cn, en))

    print("=== 修改前检查 ===")
    check_and_report(c_file)

    did_fix = False

    if fixes:
        for lineno, cn, en in fixes:
            print(f"第 {lineno} 行发现中文标点 {cn}，可改为 {en}")

        answer = input("是否应用这些修改？(y/n): ").strip().lower()
        if answer == "y":
            shutil.copyfile(c_file, c_file + ".bak")
            for lineno, cn, en in fixes:
                lines[lineno - 1] = lines[lineno - 1].replace(cn, en)
            with open(c_file, "w", encoding="utf-8") as f:
                f.writelines(lines)
            print(f"已修改 {c_file}，备份在 {c_file}.bak")

            print("=== 修改后检查 ===")
            check_and_report(c_file)
            did_fix = True
        else:
            print("未修改文件")

    while True:
        hint = "手动修改保存后输入 r 重新检查；"
        if did_fix:
            hint += "输入 u 撤销（会覆盖你的手动修改）；"
        hint += "直接回车退出："

        choice = input(hint).strip().lower()

        if choice == "":
            print("已保留当前文件")
            break

        if choice == "r":
            print("=== 重新检查 ===")
            check_and_report(c_file)
            continue

        if choice == "u" and did_fix:
            shutil.copyfile(c_file + ".bak", c_file)
            print("已撤销，恢复为修改前版本")
            break

        print("无效选项，请重新输入")


if __name__ == "__main__":
    main()