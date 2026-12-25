import subprocess   # 用来运行外部程序（这里运行 gcc）
import sys          # 用来读取命令行参数
import re

if len(sys.argv) < 2:
    print("用法：python coach.py <文件.c>")
    sys.exit(1)

c_file = sys.argv[1]

chinese_punct = {
    "；": ";", "，": ",", "（": "(", "）": ")", "｛": "{", "｝": "}",
    "：": ":", "“": '"', "”": '"', "‘": "'", "’": "'", "　": " ",
}

try:
    with open(c_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    # 读入整个文件，按行存进 lines
except FileNotFoundError:
    print(f"找不到文件：{c_file}")
    sys.exit(1)
    # 文件不存在时给中文提示并结束，不让后面的 gcc 报错

fixes = []

for i in range(len(lines)):
    line = lines[i]
    lineno = i + 1
    for cn, en in chinese_punct.items():
        if cn in line:
            print(f"第{lineno}行发现中文标点{cn},请修改成英文{en}")
            fixes.append((lineno, cn, en))

if fixes:
    answer = input("是否应用这些修改？(y/n): ").strip().lower()#.strip().lower()前者去空格，后者无论输入大小数都改成小数
    if answer == "y":
        import shutil
        shutil.copyfile(c_file, c_file + ".bak")
        # ↑ 修改前先备份，原文件保存为 xxx.c.bak

        for lineno, cn, en in fixes:
            lines[lineno - 1] = lines[lineno - 1].replace(cn, en)
        # ↑ 只替换收集到的中文标点；行号从 1 开始，下标从 0 开始

        with open(c_file, "w", encoding="utf-8") as f:
            f.writelines(lines)
        # ↑ 写回原文件

        print(f"已修改 {c_file}，备份在 {c_file}.bak")

    undo = input("修改完成，按u可撤销修改，按回车继续：").strip().lower()
    if undo == "u":
        shutil.copyfile(c_file + ".bak", c_file)
        print("已撤销修改，以恢复未修改前版本")
    else:
        print("未修改文件")

result = subprocess.run(
    ["gcc", "-fsyntax-only", c_file],
    capture_output=True,
    text=True,
    encoding="utf-8",     # 用 UTF-8 解码 gcc 输出
    errors="replace",     # 遇到无法解码的字节替换掉，而不是崩溃
)

rules = {
    # 改动1：expected 后面要有一个空格，否则匹配不到 gcc 的原文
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
    # 改动2：补上两个字符串之间的逗号；并把类型说明改正确
    "makes pointer from integer": (
        "指针和整数类型混用",
        "检查是否把整数赋给了指针，或漏了 & / *"
    ),
    "stray": (
        "出现了非法字符（可能是中文标点）",
        "检查是否输入了中文的 ；，（）“” 等全角符号，改成英文标点"
    ),
}

pattern = re.compile(r"^(.+?):(\d+):(\d+): (error|warning): (.+)$")
errors = []

# 改动3：gcc 的错误信息在 stderr 里，不是 stdout
for text in result.stderr.splitlines():
    m = pattern.match(text)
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

        tip_type = "未收录的错误"
        # 改动4：中文笔误“规矩”改为“规则”
        tip = "暂时没有对应的中文规则，请参考原文"

        for key, (t, s) in rules.items():
            if key in msg:
                tip_type, tip = t, s
                break

        print(f"    提示：{tip_type} —— {tip}")
        print(f"    原文：{msg}")