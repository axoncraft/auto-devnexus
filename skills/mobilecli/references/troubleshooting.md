# 排障：现象 → 根因 → 处置

先跑 `python scripts/mobilecli.py doctor`，它会把问题定位到 SDK / AVD / 设备 / mobilecli 四层之一。下表是 doctor 之外仍需人判断的几类。

## 速查表

| 现象 | 最可能的原因 | 直接处置 |
|------|--------------|----------|
| `sdkmanager` 报 `Java version 17 or higher is required` 并秒退 | JDK 版本串解析误判 | 设 `SKIP_JDK_VERSION_CHECK=1` |
| `sdkmanager` 报找不到自身 / 路径错误 | `cmdline-tools` 没放在 `latest/` 下 | 重命名目录为 `<sdk-root>/cmdline-tools/latest` |
| `emulator -list-avds` 为空 | 还没建 AVD，或 `ANDROID_AVD_HOME` 指错 | `avdmanager create avd` |
| 模拟器启动即退出 | 缺系统镜像、加速不可用、或镜像架构不对 | 看 emulator 日志尾部；跑 `emulator-check accel` |
| `adb devices` 里没有设备 | 模拟器没起来 / adb server 状态脏 | `adb kill-server` 后重试 |
| 设备是 `offline` | 启动中，或 adb 与设备版本不匹配 | 等；持续则重启模拟器 |
| 截图全黑 | 抢在首帧前截图，或屏幕处于休眠 | 等 10–15 秒；确认 `mWakefulness=Awake` |
| 截图报错 / 拿不到画面 | GPU 模式与无头冲突 | 换 `-gpu swiftshader_indirect` |
| `uiautomator dump` 无输出且退出码 137 | 被 OOM kill | 改用 `mobilecli dump ui` |
| `dump ui` 偶发返回空 | 无障碍层抖动 | 重试；确认画面已稳定 |
| SSH 拉起的后台进程跑一会儿就消失 | 进程随会话被回收 | 用计划任务 / `setsid` 脱离会话树 |
| SSH 会话里找不到 `mobilecli` | npm 全局目录不在系统级 `Path` | 把 npm 前缀目录加进机器级 `Path`，重连即可 |
| `webview list` 是空的 | 应用没开 WebView 调试 | 在 debug 构建里开启，或用 `cdp-control` 连 |
| 启 `--headed` 报无法显示 | 纯 SSH 会话没有桌面 | 用无头模式 + 截图/元素树 |

---

## 1. 截图全黑

**现象**：`mobilecli screenshot` 返回 `status: ok`，文件存在，但打开是纯黑；文件只有几 KB。

**根因**：`sys.boot_completed=1` 只代表系统服务起来了，Launcher 首帧还没画。此时抓帧拿到的是空 surface。

**怎么判**：看文件大小。纯黑 PNG 压缩率极高，1080×2400 也只有 5–10 KB；正常画面是几百 KB 到 1 MB 以上。这个判据比任何状态查询都快。

**处置**：`boot_completed` 之后再等 10–15 秒。`scripts/mobilecli.py boot` 默认就带 15 秒预热，`shot` 会在文件过小时直接报错而不是假装成功。

顺带排除另一种可能：屏幕休眠。先查状态再决定：

```bash
adb shell dumpsys power | grep mWakefulness     # 期望 Awake
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
```

## 2. uiautomator dump 被 OOM kill

**现象**：`adb shell uiautomator dump /sdcard/ui.xml` 没有任何输出，退出码 137，目标文件不存在；`uiautomator dump --compressed` 与 `adb exec-out uiautomator dump /dev/tty` 同样失败，后者只打印一行 `Killed`。

**根因**：137 = 128 + 9（SIGKILL），设备端内存不足被内核杀掉，不是权限问题也不是文件系统问题。

**处置**：不要用原生 `uiautomator` 命令取树，改用 `mobilecli dump ui`——它走自己的通道，同一台设备上可以正常返回完整元素树。若偶尔返回空，重试一到两次。

这也是为什么本 Skill 的脚本不封装 `uiautomator`：与其封装一个在大内存设备上不稳定、在小内存设备上碰运气的东西，不如指向稳定的那条路。

## 3. 后台进程随 SSH 会话消失

**现象**：`ssh <host> "powershell -Command Start-Process ... -WindowStyle Hidden"` 返回成功，几分钟后进程不见了，日志停在中间某一步。

**根因**：Windows 下通过 SSH 会话拉起的子进程会随会话关闭被回收；POSIX 下没做 `setsid` 的进程会被 SIGHUP 带走。表现为「命令成功但副作用丢失」，很容易误判成工具 bug。

**处置**：需要活得比终端久的任务交给系统调度器。

```powershell
# Windows：计划任务脱离会话树（SYSTEM 身份，无需登录会话）
$action    = New-ScheduledTaskAction -Execute 'pwsh.exe' -Argument '-NoProfile -File C:\path\task.ps1'
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName 'AndroidAvdTask' -Action $action -Principal $principal -Force
Start-ScheduledTask -TaskName 'AndroidAvdTask'
```

```bash
# POSIX
setsid <command> > log.txt 2>&1 < /dev/null &
```

顺带一个同源结论：**改完系统级环境变量后不需要重启 sshd**。Windows OpenSSH 每条新连接都会重建环境块，重连即可看到新值。

## 4. 硬件加速看起来开了却不能用

**现象**：`Enable-WindowsOptionalFeature -FeatureName HypervisorPlatform` 返回 `RestartNeeded: True`，但不确定到底能不能用；或者模拟器启动后巨慢。

**根因**：`RestartNeeded` 只表示组件进入了待重启队列。如果 Hyper-V 本来就在运行，WHPX 往往当场可用。

**处置**：用实测代替猜测。

```bash
<sdk-root>/emulator/emulator-check accel
```

输出包含 `is installed and usable` 就是能用，不必重启（也就避免了一次 Docker / WSL2 中间断）。反之如果明确报未安装，才需要重启。

「启动后巨慢」另有一个常见原因：装了与宿主架构不匹配的系统镜像。x86 宿主上跑 ARM 镜像会退化成纯软件模拟，慢一个数量级。用 `avdmanager list avd` 或看 `config.ini` 里的 `abi.type` 确认。

## 5. 设备 id 用错

**现象**：`mobilecli devices` 明明列出设备，但 `--device emulator-5554` 报「设备不存在」。

**根因**：`mobilecli` 对模拟器用的是 AVD 名作为设备 id，`emulator-5554` 是 adb 的 serial，两个体系不通用。

**处置**：以 `mobilecli devices` 的输出为准。需要 adb serial 时（例如回退到 `adb exec-out screencap`），单独取 `adb devices` 的第一列。

## 6. 内存不够导致行为诡异

**现象**：能启动、能截图，但取元素树偶发失败、应用装到一半失败、跑一会儿进程被杀。

**根因**：AVD 内存分配偏低（默认 2 GB 左右），叠加宿主上其他负载（容器、IDE、浏览器）后余量不足。

**处置**：把 `hw.ramSize` 提到 4096；同时确认宿主同一时刻只开一台 AVD。宿主要跑 Docker / WSL2 时，注意给它们和 AVD 之间的总量留出余量，不要都顶到上限。

## 7. 计划任务返回 0x1，脚本自己的日志一行都没生成

**现象**：计划任务 `LastTaskResult = 0x1`；脚本内部的日志文件根本没被创建。奇怪的是同一脚本在交互式会话里手动跑没问题。

**两个常见根因**：

1. **脚本编码**。Windows PowerShell 5.1 会把「无 BOM 的 UTF-8」按 ANSI/GBK 解码，中文注释的字节可能连带吃掉行尾换行，于是 `#` 注释把下一行吞进注释、花括号配对被破坏，整个脚本**解析失败** → 退出码 1，正文一行都没执行，日志自然不存在。
   处置：交给 `-File` 执行的 `.ps1` 要么纯 ASCII、要么存成 UTF-8 with BOM；更省事的做法是统一用 **pwsh 7**（默认按 UTF-8 解析），对应 `New-ScheduledTaskAction -Execute 'pwsh.exe'`。
2. **主体与登录会话不匹配**。`-LogonType S4U` 在部分机器上直接失败；`-LogonType Interactive` 要求该用户有活动会话，重启后无人登录就不会触发。要让守护任务在**重启后无人登录**时也能拉起，用 `-UserId 'SYSTEM' -LogonType ServiceAccount`，并把脚本里依赖 `%APPDATA%`、`$HOME` 的路径全部改成绝对路径。

**最快的判定方式**：在能跑的会话里用完全相同的命令行手动执行一次 `pwsh -NoProfile -File <脚本>`，拿到真实报错再对症；不要对着计划任务的历史结果猜。
