# DebugCoach C

一个面向 C 语言初学者的本地报错答疑工具：用本机 `gcc` 做语法检查，
把英文报错解析成中文提示；在用户确认后，可以自动修复“中文标点”这类简单错误。

不联网、不调用 API、不需要第三方 Python 库。

## 功能

- 调用 `gcc -fsyntax-only` 检查 `.c` 文件，不生成可执行文件
- 解析 gcc 报错（文件、行号、列号、级别、信息），用本地规则表给出中文提示
- 中文标点预检查：发现 `；，（）“”` 等，按行提示应替换成哪个英文符号
- 用户输入 `y` 后才修改文件：先备份 `.bak`，只替换中文标点，修改后重新检查
- 可随时撤销：交互中按 `u`，或执行 `--undo`
- 每次检查保存 JSON 报告到 `outputs/`
- `--watch`：保存文件后自动重新检查
- `gui.py`：置顶悬浮窗，可选文件、可立即检查、保存后自动刷新、可拖动、半透明
- 可打包为 `DebugCoach.exe`，双击运行，选择 `.c` 文件即可

## 截图

![DebugCoach C 悬浮窗](docs/screenshot.png)

> 截图放在 `docs/screenshot.png`（把窗口截图保存到项目里这个位置）。

## 环境要求

- Python 3
- 本机安装 `gcc` 并加入 PATH
  例：MSYS2 MinGW，路径 `C:\msys64\ucrt64\bin`；终端里执行 `gcc --version` 能显示版本号即可
- 不需要安装第三方库

## 使用方法

### 1. 命令行检查

```bash
python coach.py sample_err.c