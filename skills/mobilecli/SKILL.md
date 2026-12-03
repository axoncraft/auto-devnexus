---
name: mobilecli
description: 用 mobilecli 驱动 Android 模拟器与真机做自动化验证——起 AVD、装 APK、点击滑动输入、截图取证、读 UI 树与 WebView 内容、抓日志与崩溃。当任务需要「在模拟器上跑一遍」「装个 APK 看看」「截个图给我看界面」「点一下这个按钮」「看看 WebView 里是什么」「这台机器上有没有可用的 AVD」时使用。凡出现 mobilecli、adb、emulator、AVD、sdkmanager、system-image、APK、Android 模拟器、WebView 调试、uiautomator、screencap 等字样，或需要跨 Windows / macOS / Linux 乃至经 SSH 远程调度一台机器上的模拟器时，都先加载本 Skill。不适用：iOS 真机签名与描述文件排障，以及需要宿主已登录态网页操作（用 browser-skill）。
---

# mobilecli：Android 设备自动化验证

一条命令把「有台安卓机器能跑我的 App」变成可重复的验证动作：起模拟器 → 装包 → 操作 → 截证 → 读状态 → 关停。

## 心智模型：三层，别混在一起想

排查时先判断问题落在哪一层，能省掉大半瞎试。

| 层 | 是什么 | 坏了的表现 |
|------|--------|------------|
| **SDK** | Android 命令行工具与系统镜像，落在 `<sdk-root>` | `adb` / `emulator` 命令不存在，`sdkmanager` 报错 |
| **AVD** | 一台虚拟设备定义（机型 + 系统镜像 + 硬件参数） | `emulator -list-avds` 是空的，或启动即闪退 |
| **移动设备** | 真正跑起来的模拟器/真机进程 | `adb devices` 里没有 `device`，或状态是 `offline` |
| **mobilecli** | 架在 adb 之上的操作层（截图、UI 树、WebView、日志） | 设备在线但取不到画面 / 元素树 |

`mobilecli` **不替代** adb 与 emulator，它是上层封装。所以「设备起不来」永远是 SDK 或 AVD 的问题，先别怀疑 mobilecli。

## 第一步永远是体检

```bash
python scripts/mobilecli.py doctor
```

逐项打印 Node、npm、JDK、SDK 组件、`adb`/`emulator`/`sdkmanager` 路径、硬件加速状态、AVD 清单、mobilecli 版本，每行带 PASS / FAIL / WARN。**先看这份报告再动手**，比凭感觉试命令快得多。

`--sdk <path>` 可以显式指定 SDK 根目录；不指定时按 `ANDROID_HOME` → `ANDROID_SDK_ROOT` → 各平台默认位置 依次探测。

## 安装

完整步骤（含每个坑的原因）见 [`references/install.md`](references/install.md)。最短路径是三步：

```bash
# 1. 只装命令行工具，不装 Android Studio（省 1.5 GB，功能等价）
#    下载地址与解压方式见 references/install.md
# 2. 装 SDK 组件
sdkmanager --sdk_root="<sdk-root>" "platform-tools" "emulator" "platforms;android-35" "system-images;android-35;google_apis;x86_64"
# 3. 装 mobilecli
npm install -g mobilecli@latest
```

有两个地方几乎人人会踩，写在这里省你一次踩：

- **`sdkmanager` 会误判 JDK 17**。它内部按三位数比较版本（`170` 代表 17.0），而 `java version "17"` 解析出来是 `17`，于是报 `Java version 17 or higher is required.` 直接秒退。设 `SKIP_JDK_VERSION_CHECK=1` 即可（脚本自带的官方逃生门），不是你的 JDK 有问题。
- **镜像必须选 x86_64 / arm64 里与宿主匹配的那个**。在 x86 机器上装 ARM 镜像会退化成纯软件模拟，慢到没法用来做验证。

## 日常操作

按意图查表，完整参数见 [`references/commands.md`](references/commands.md)。

| 想做什么 | 命令 |
|----------|------|
| 看有哪些机器 | `mobilecli devices --include-offline` |
| 起一台离线 AVD | `mobilecli device boot --device <avd-name>` |
| 装 APK / 启动 App | `mobilecli apps install <apk> --device <id>` / `mobilecli apps launch <pkg> --device <id>` |
| 看当前界面 | `mobilecli screenshot --device <id> -o screen.png` |
| 点 / 滑 / 长按 | `mobilecli io tap --device <id> 540,1200` |
| 读界面元素树 | `mobilecli dump ui --device <id>` |
| 读 WebView | `mobilecli webview list` / `webview query` / `webview eval` |
| 看日志与崩溃 | `mobilecli device logs --device <id> --limit 100` / `device crashes list` |
| 关掉释放内存 | `mobilecli device shutdown --device <id>` |

`<id>` 的取值有个坑：**模拟器的 device id 是 AVD 名，不是 `emulator-5554`**。`mobilecli devices` 打出来什么就用什么。

跨平台一键起停并等到真正可用，用附带的脚本（它把下面「时序」那两条坑固化成了默认行为）：

```bash
python scripts/mobilecli.py boot --avd <avd-name>        # 无头启动 + 等 boot_completed + 预热
python scripts/mobilecli.py shot --out screen.png        # 截图并校验不是纯黑
python scripts/mobilecli.py stop --avd <avd-name>
```

用 `--cold` 强制冷启动（不复用也不保存快照），让每次验证的初始状态一致；不加时走快照恢复，通常几秒就绪，但可能带着上一轮装过的应用。`--reuse` 允许复用已在运行的同名 AVD，而不是直接报错退出。

## 三条会咬人的时序

这三条不是洁癖，是实测踩过、会导致「明明起来了却全是黑的」的根因。详细现象与判定见 [`references/troubleshooting.md`](references/troubleshooting.md)。

1. **`sys.boot_completed=1` 不等于能截图。** 系统报告启动完成后，Launcher 首帧还要 10–15 秒才画出来。抢跑拿到的是纯黑 PNG（几 KB）；正常画面是几百 KB 到 1 MB 以上。**用文件大小当判据最省事**：小于 100 KB 就再等等。
2. **别用 `adb shell uiautomator dump` 取元素树。** 它在大内存 AVD 上容易被 OOM kill（退出码 137），静默失败。用 `mobilecli dump ui`，它走自己的通道，稳定得多；偶发返回空时重试一次即可。
3. **屏幕可能是灭的。** 先 `adb shell dumpsys power | grep mWakefulness` 确认是 `Awake`；不是就先 `input keyevent KEYCODE_WAKEUP` 再截图。

## 远程拓扑：把某台机器当设备农场

常见做法是本机写代码、另一台机器跑模拟器，通过 SSH 调度。这时有三件事必须提前想清楚，否则会得到「命令成功但进程莫名消失」：

- **长任务不要挂在会话上**。Windows 上通过 SSH 用 `Start-Process` 拉起的后台进程，会随会话关闭被回收。要让它活得比终端久，用计划任务（`Register-ScheduledTask` + `Start-ScheduledTask`）脱离会话树；POSIX 上 `setsid` / `nohup` 通常够用。具体写法见 [`references/troubleshooting.md`](references/troubleshooting.md)。
- **非交互会话读的是系统级环境变量**，而且 Windows 的 OpenSSH 每条新连接都会重建环境块，所以改完机器级变量新会话立即可见，**不需要重启 sshd**。
- **资源配置要留余量**。一台 AVD 建议 4 GB 内存；如果同机还跑容器（Docker / WSL2），注意别把宿主内存挤爆，同时只开一台。

## 边界：这些事别用它

- **不要拿它做像素级视觉回归**。软件渲染（`swiftshader_indirect`）在无头场景更稳，但字体抗锯齿会有细微差异；需要严格比对时用真机。
- **不要用它下单、支付、发消息**。它有能力，但这类动作应该有明确的人工确认环节。
- **不要指望它替代真机兼容性测试**。模拟器验证的是「逻辑与流程」，不是「机型适配」。
