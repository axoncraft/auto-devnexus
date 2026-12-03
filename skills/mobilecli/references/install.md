# 从零装好 Android 模拟器与 mobilecli

目标：在一台干净的 Windows / macOS / Linux 上，用命令行把官方模拟器跑起来，不装 Android Studio。

## 0. 前置检查

| 依赖 | 要求 | 为什么 | 怎么验 |
|------|------|--------|--------|
| Node.js | ≥ 16 | `mobilecli` 是 npm 包 | `node --version` |
| npm | ≥ 8 | 全局装 mobilecli | `npm --version` |
| JDK | ≥ 17 | `sdkmanager` / `avdmanager` 是 Java 程序 | `java -version` |
| 虚拟化 | 已开启 | 模拟器要硬件加速才可用 | 见第 5 节 |
| 磁盘 | ≥ 8 GB 空闲 | 工具 + 系统镜像约 5 GB | `df -h` / `dir` |

## 1. 为什么可以不装 Android Studio

Android Studio 提供的 SDK 管理能力，本质上是 `sdkmanager` 与 `avdmanager` 的图形外壳。纯命令行场景（CI、无头机、SSH 远端）不需要 IDE，只装 `command-line-tools` 就够，省下约 1.5 GB 与一个 GUI 依赖，功能完全等价。

要创建 AVD 时，`avdmanager` 的命令行等价物是完整的；只有需要「可视化管理 AVD 与实时看画面」时，才值得回头装 IDE。

## 2. 下载并摆放 command-line-tools

官方下载地址按平台区分（版本号会更新，取 `_latest.zip`）：

```text
https://dl.google.com/android/repository/commandlinetools-win-<build>_latest.zip
https://dl.google.com/android/repository/commandlinetools-mac-<build>_latest.zip
https://dl.google.com/android/repository/commandlinetools-linux-<build>_latest.zip
```

`<build>` 形如 `13114758`。用 HEAD 请求探一下哪个可用即可，不要硬编码版本号。

**目录摆放有个必须遵守的结构**：解压出来的 `cmdline-tools/` 必须重命名为 `latest`，放在 `<sdk-root>/cmdline-tools/latest/`。如果直接放成 `<sdk-root>/cmdline-tools/bin/`，`sdkmanager` 会找不到自己，报路径错误。

```text
<sdk-root>/
├── cmdline-tools/latest/bin/sdkmanager
├── platform-tools/adb
├── emulator/emulator
├── platforms/android-35/
├── system-images/android-35/google_apis/x86_64/
└── licenses/
```

推荐把 SDK 放在**短路径、无空格、机器级可读**的位置，例如 `C:\Android\Sdk` 或 `/opt/android-sdk`。放在用户目录深处（`%LOCALAPPDATA%`、`~/Library/...`）时，构建工具链容易撞上长路径限制，且机器级环境变量指向用户目录本身也不合理。

## 3. 让 sdkmanager 接受你的 JDK

这是一个纯粹的误判，不是环境问题。

`sdkmanager.bat` / `sdkmanager` 内部会把 `java -version` 解析成数字再比较，判据是「是否小于 170」（即 17.0）。而 Oracle JDK 17 输出的是：

```text
java version "17" 2021-09-14 LTS
```

解析出来只有 `17`，于是 `17 < 170` 成立，直接输出：

```text
Java version 17 or higher is required.
To override this check set SKIP_JDK_VERSION_CHECK
```

然后秒退。**处置**：调用前设环境变量 `SKIP_JDK_VERSION_CHECK=1`（官方给的逃生门），JDK 本身不用动。

```bash
# bash
export SKIP_JDK_VERSION_CHECK=1
export JAVA_HOME=/path/to/jdk-17
```

```powershell
# PowerShell
$env:SKIP_JDK_VERSION_CHECK = '1'
$env:JAVA_HOME = 'C:\Program Files\Java\jdk-17'
```

另外注意 `where java` / `which java` 可能先命中 `Oracle\Java\javapath\java.exe` 这类影子程序，显式设 `JAVA_HOME` 指向真身更稳妥。

## 4. 装组件

```bash
sdkmanager --sdk_root="<sdk-root>" --licenses     # 一路 y
sdkmanager --sdk_root="<sdk-root>" \
  "platform-tools" \
  "emulator" \
  "platforms;android-35" \
  "build-tools;35.0.0" \
  "system-images;android-35;google_apis;x86_64"
```

几点选择依据：

- **`google_apis` 而不是 `google_play`**：两者都带 GMS，但 `google_apis` 镜像允许 `adb root`、可以进应用私有目录，排查问题时方便得多。需要 Play 商店环境时再单独建一台。
- **CPU 架构必须与宿主一致**：x86_64 宿主用 `x86_64` 镜像，Apple Silicon 用 `arm64-v8a`。装错不会报错，只会慢到没法做验证。
- **`build-tools` 只在要打包时才需要**；纯装包验证可以省掉。

## 5. 打开硬件加速

模拟器支持三种加速后端，选哪个取决于宿主已开了什么：

| 宿主情况 | 用哪个 | 说明 |
|----------|--------|------|
| 已启用 Hyper-V / WSL2 / Docker Desktop（Windows） | **WHPX**（Windows Hypervisor Platform） | 与 Hyper-V 共存；不要再装 HAXM，它已淘汰且与 Hyper-V 冲突 |
| 未启用 Hyper-V（Windows） | AEHD / HAXM 替代品 | 装完需重启 |
| Linux | KVM | 确认 `/dev/kvm` 存在且当前用户在 `kvm` 组 |
| macOS | Hypervisor.framework | 系统自带 |

Windows 开启 WHPX：

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -NoRestart
```

它通常返回 `RestartNeeded: True`。但**如果 Hyper-V 本来就在运行，WHPX 往往当场就可用**，不必急着重启——先用下面的命令确认再决定：

```bash
<sdk-root>/emulator/emulator-check accel
# 期望输出包含：WHPX(10.0.26300) is installed and usable.
```

`RestartNeeded=True` 只说明组件被排进了待重启队列，不等于「现在不能用」。以 `emulator-check accel` 的实际输出为准，能省掉一次不必要的重启（也就省掉了重启带来的容器中断）。

## 6. 创建 AVD

```bash
avdmanager create avd --name <avd-name> \
  --package "system-images;android-35;google_apis;x86_64" \
  --device "pixel_7"
```

`--device` 可省略，省略时用默认硬件配置。可用机型用 `avdmanager list device` 查。

创建后调 `~/.android/avd/<avd-name>.avd/config.ini` 里几个真正影响体验的键：

```ini
hw.ramSize=4096                    # 2 GB 偏紧，跑 WebView 应用容易 OOM
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect   # 无头场景最稳；有桌面会话可用 host
hw.keyboard=yes                    # 允许 adb 输入中文
disk.dataPartition.size=6G
showDeviceFrame=no
```

## 7. 装 mobilecli

```bash
npm install -g mobilecli@latest
mobilecli --version
```

顺手验证一次跨会话可见性：如果你是通过 SSH 用另一台机器调度，新开一个连接再跑 `mobilecli --version`。npm 全局目录（Windows 上通常是 `%APPDATA%\npm`）必须在系统级 `Path` 里，否则 SSH 会话找不到命令。

## 8. 验收

```bash
python scripts/mobilecli.py doctor
python scripts/mobilecli.py boot --avd <avd-name>
python scripts/mobilecli.py shot --out screen.png
python scripts/mobilecli.py stop --avd <avd-name>
```

四条全过，环境就算就绪。`doctor` 里每一项都应该能对上前面某一节，对不上就回对应节补。

## 9. 远端拓扑：让机器活过你的终端

把模拟器跑在另一台机器上、经 SSH 调度时，最容易踩的是「命令返回成功，进程几分钟后消失」。

原因：Windows 上通过 SSH 会话用 `Start-Process` 拉起的子进程，会随会话关闭被回收。POSIX 下会话结束发 SIGHUP，没做 `setsid` / `nohup` 的进程同样会被带走。

**处置**：需要活得比终端久的任务，交给系统级调度器。

```powershell
# Windows：用计划任务脱离会话树
$action  = New-ScheduledTaskAction -Execute 'powershell.exe' `
             -Argument '-NoProfile -ExecutionPolicy Bypass -File C:\path\to\task.ps1'
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName 'AndroidAvdTask' -Action $action -Principal $principal -Force
Start-ScheduledTask -TaskName 'AndroidAvdTask'
```

```bash
# POSIX：setsid 起独立会话，输出重定向到日志
setsid emulator -avd <avd-name> -no-window -no-audio -gpu swiftshader_indirect \
  > ~/.android/emulator.log 2>&1 < /dev/null &
```

另外两条与远端相关的结论（都实测过）：

- **改完系统级环境变量不需要重启 sshd**。Windows OpenSSH 每条新连接都会重建环境块，新会话立即可见；只需要重连，不用重启服务。
- **需要 GUI 的动作（`--headed`）在纯 SSH 会话里做不到**。窗口需要有桌面会话承载；无头模式配合截图与 UI 树已经能覆盖绝大多数验证需求。
