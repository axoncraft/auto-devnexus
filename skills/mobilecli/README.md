# mobilecli

用 `mobilecli` 驱动 Android 模拟器与真机做自动化验证：起 AVD、装 APK、点击滑动、截图取证、读 UI 树与 WebView、抓日志与崩溃。

面向两类场景：

- **本机开发**：写完 App 想在模拟器上跑一遍、看看界面到底长什么样。
- **远程设备农场**：代码在本机，模拟器跑在另一台机器上，经 SSH 调度。

## 功能特性

- 一条命令完成环境体检（Node / JDK / SDK / 加速 / AVD / mobilecli），结论直接是 PASS / FAIL
- 无头启动 AVD 并等到**真正可截图**为止，把「启动完成 ≠ 能截图」这个时序坑固化进默认行为
- 截图带有效性校验：纯黑图会被识别出来而不是静默返回
- 跨平台：Windows / macOS / Linux 同一套命令，SDK 路径自动探测
- 纯 Python 标准库，零 pip 依赖

## 目录结构

```text
skills/mobilecli/
├── SKILL.md                      # AI 助手入口：触发条件、心智模型、命令速查
├── README.md                     # 本文件
├── scripts/
│   ├── mobilecli.py              # 跨平台驱动：doctor / boot / wait / shot / stop / avds / env
│   └── mobilecli.sh              # POSIX 薄封装，转发到 .py
└── references/
    ├── install.md                # 从零装 SDK + AVD + mobilecli，含每个坑的原因
    ├── commands.md               # mobilecli 全命令表与参数约定
    └── troubleshooting.md        # 现象 → 根因 → 处置
```

## 快速使用

```bash
# 1. 先体检，看清楚缺什么
python scripts/mobilecli.py doctor

# 2. 起一台 AVD，等到能截图为止
python scripts/mobilecli.py boot --avd <avd-name>

# 3. 截一张，确认不是纯黑
python scripts/mobilecli.py shot --out screen.png

# 4. 用完关掉，把内存还回去
python scripts/mobilecli.py stop --avd <avd-name>
```

用 `--cold` 强制冷启动（不复用也不保存快照），保证每次验证的初始状态一致；不加时走快照恢复，几秒就能就绪，但可能带着上一轮装过的应用。

`--sdk` 可显式指定 SDK 根目录；不指定时按 `ANDROID_HOME` → `ANDROID_SDK_ROOT` → 平台默认路径依次探测。
显式指定设备用 `--device <id>`，模拟器的 id 就是 AVD 名。

## 工作流程

1. **doctor** 定位问题层级：SDK / AVD / 设备 / mobilecli 四层，先看报告再动手。
2. **boot** 以 `-no-window` 无头拉起 emulator，轮询 `sys.boot_completed`，随后强制预热若干秒（默认 15s）等 Launcher 首帧。
3. **shot** 优先用 `mobilecli screenshot`，不可用时回退 `adb exec-out screencap`；输出小于阈值直接判为「疑似纯黑」并返回非零。
4. **stop** 先 `adb emu kill`，再兜底杀进程，确认真的退出。

## 输出示例

```text
$ python scripts/mobilecli.py doctor
[PASS] sdk-root            /path/to/Android/Sdk
[PASS] adb                 Android Debug Bridge version 1.0.41
[PASS] emulator            emulator 35.x
[PASS] acceleration        WHPX is installed and usable
[PASS] avd                 <avd-name>
[WARN] mobilecli           not found on PATH (npm install -g mobilecli@latest)
```

```text
$ python scripts/mobilecli.py boot --avd <avd-name>
{"avd": "<avd-name>", "device_id": "<avd-name>", "state": "online", "boot_seconds": 61.6, "warmup_seconds": 15}
```

## 相关 Skill

- `cdp-control`：WebView 内部调试走 CDP 时更合适，两者可以串起来用（mobilecli 起设备，cdp 深挖页面）
- `dev-test`：把设备验证编排进测试流程
