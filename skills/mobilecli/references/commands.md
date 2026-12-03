# mobilecli 命令表

按意图组织。所有子命令都接受 `--device <id>`，也可以设环境变量 `MOBILECLI_DEVICE` 作为默认值。

> **设备 id 约定**：模拟器的 id 是 **AVD 名**，不是 `emulator-5554`。用 `mobilecli devices` 打出来的值。

## 设备生命周期

```bash
mobilecli devices                       # 已启动的设备
mobilecli devices --include-offline     # 含离线 AVD，能看到可启动的清单
mobilecli devices --platform android --type emulator

mobilecli device boot    --device <id>              # 后台无头启动
mobilecli device boot    --device <id> --headed     # 带窗口（需要桌面会话）
mobilecli device reboot  --device <id>
mobilecli device shutdown --device <id>
mobilecli device info    --device <id>              # OS、版本、分辨率
mobilecli device orientation get --device <id>
mobilecli device orientation set --device <id> landscape
```

## 应用

```bash
mobilecli apps install   <apk-path> --device <id>
mobilecli apps launch    <package-name> --device <id>
mobilecli apps terminate <package-name> --device <id>
mobilecli apps list      --device <id>
mobilecli apps foreground --device <id>      # 当前前台包名与 Activity
mobilecli apps uninstall <package-name> --device <id>
```

`apps foreground` 是判断「应用到底起来了没有」最快的手段，比看截图可靠。

## 输入

坐标单位为物理像素；不确定时先用 `dump ui` 拿到元素的 `rect` 再点。

```bash
mobilecli io tap       --device <id> 540,1200
mobilecli io doubletap --device <id> 540,1200
mobilecli io longpress --device <id> 540,1200
mobilecli io swipe     --device <id> 540,1800,540,600
```

## 取证

```bash
mobilecli screenshot --device <id> -o screen.png
mobilecli screenshot --device <id> -o screen.jpg -f jpeg -q 85
mobilecli screenshot --device <id> -o small.png --max-size 800

mobilecli dump ui   --device <id>          # 元素树 JSON：ref / type / label / identifier / rect / clickable
mobilecli snapshot  --device <id>          # 元素树的纯文本形态，人读更快

mobilecli screenrecord --device <id> -o clip.mp4
mobilecli screencapture --device <id> -f mjpeg | ffplay -   # 实时画面流
```

**截图的两个判据**：文件小于约 100 KB 基本等于纯黑未绘制帧；`mWakefulness` 不是 `Awake` 时先唤醒再截。详见 `troubleshooting.md`。

`dump ui` 与截图要分开看：截图证明「画面画出来了」，元素树证明「结构可被无障碍层读到」。两者偶发不同步是正常的，抓不到元素时先确认画面是否已经稳定。

## WebView

混合应用（Tauri / Capacitor / Cordova / 原生 WebView）的页面问题，用这一组比截图猜要准得多。

```bash
mobilecli webview list  --device <id>
mobilecli webview query <webview-id> "button.submit" --device <id>
mobilecli webview eval  <webview-id> "document.title" --device <id>
```

前提是应用侧开启了 WebView 调试（Android 上通常由宿主在 debug 构建里 `WebView.setWebContentsDebuggingEnabled(true)`）。没开时 `webview list` 会是空的，这不算工具故障。

## 文件

比 `adb pull` 更省事，尤其是取应用私有目录时。

```bash
mobilecli fs ls   --device <id> /sdcard
mobilecli fs ls   --device <id> <package-name> /files
mobilecli fs pull --device <id> /sdcard/a.txt ./a.txt
mobilecli fs push --device <id> ./a.txt /sdcard/a.txt
mobilecli fs mkdir --device <id> -p /sdcard/tmp/x
mobilecli fs rm   --device <id> -r /sdcard/tmp
```

## 日志与崩溃

```bash
mobilecli device logs --device <id> --limit 100
mobilecli device logs --device <id> --filter level=Error
mobilecli device logs --device <id> --filter process=<pkg> --filter level!=Debug
mobilecli device crashes list --device <id>
mobilecli device crashes get  --device <id> <crash-id>
```

过滤键：`pid` / `process` / `tag` / `level` / `subsystem` / `category` / `message`。`--filter` 可重复，`key=value` 为包含、`key!=value` 为排除。

## 设备端代理与远程设备

```bash
mobilecli agent status  --device <id>   # Android 上通常直接是就绪，因为走 adb
mobilecli agent install --device <id>   # iOS 真机才需要装设备端代理

mobilecli remote list-devices
mobilecli remote allocate --platform ios --version ">=18" --name "iPhone*" --wait
mobilecli remote release  --device <id>
```

## 其他

```bash
mobilecli url  --device <id> https://example.com   # 用默认浏览器打开链接或深链
mobilecli server start --listen localhost:12000
mobilecli completion bash > /etc/bash_completion.d/mobilecli
```

## 通用 flag

| flag | 作用 |
|------|------|
| `--device <id>` | 目标设备，默认读 `MOBILECLI_DEVICE` |
| `--insecure-storage` | 令牌存明文文件而非系统钥匙串，用于没有钥匙串的无头机 |
| `-v` / `--verbose` | 打印底层 adb 调用，排障时有用 |
| `-h` / `--help` | 任一子命令都支持 |
