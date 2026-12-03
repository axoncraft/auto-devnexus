#!/usr/bin/env python3
"""mobilecli 驱动助手：探测 Android SDK、无头起停 AVD、截图并校验有效性。

纯 Python 标准库，Windows / macOS / Linux 通用。
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

# 让中文输出在 Windows 控制台与重定向场景下不乱码
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

IS_WIN = os.name == "nt"
EXE_SUFFIX = ".exe" if IS_WIN else ""
BAT_SUFFIX = ".bat" if IS_WIN else ""

# 截图小于这个字节数基本可以断定是纯黑的未绘制帧
BLANK_PNG_THRESHOLD = 100_000


def say(msg):
    print(f"[mobilecli] {msg}", flush=True)


def fail(msg, code=1):
    print(f"[mobilecli] ERROR {msg}", file=sys.stderr, flush=True)
    sys.exit(code)


def run(cmd, timeout=60):
    """跑一条命令，返回 (returncode, 合并后的输出文本)。命令不存在时返回 None。"""
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        return proc.returncode, (proc.stdout or "").strip()
    except FileNotFoundError:
        return None
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def resolve_sdk(cli_value):
    candidates = []
    if cli_value:
        candidates.append(Path(cli_value))
    for env_name in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(env_name)
        if value:
            candidates.append(Path(value))

    system = platform.system()
    if system == "Windows":
        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            candidates.append(Path(local_appdata) / "Android" / "Sdk")
        candidates.append(Path("C:/Android/Sdk"))
    elif system == "Darwin":
        candidates.append(Path.home() / "Library" / "Android" / "sdk")
    else:
        candidates.append(Path.home() / "Android" / "Sdk")

    for path in candidates:
        if path.is_dir():
            return path
    return None


def tool(sdk, *parts):
    if sdk is None:
        return None
    candidate = sdk.joinpath(*parts)
    return candidate if candidate.exists() else None


def sdk_tools(sdk):
    return {
        "adb": tool(sdk, "platform-tools", f"adb{EXE_SUFFIX}"),
        "emulator": tool(sdk, "emulator", f"emulator{EXE_SUFFIX}"),
        "emulator_check": tool(sdk, "emulator", f"emulator-check{EXE_SUFFIX}"),
        "sdkmanager": tool(sdk, "cmdline-tools", "latest", "bin", f"sdkmanager{BAT_SUFFIX}"),
        "avdmanager": tool(sdk, "cmdline-tools", "latest", "bin", f"avdmanager{BAT_SUFFIX}"),
    }


def mobilecli_bin():
    found = shutil.which("mobilecli")
    return found


def list_avds(emulator):
    if not emulator:
        return []
    rc, out = run([str(emulator), "-list-avds"])
    if rc != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip() and not line.startswith("INFO")]


def adb_devices(adb):
    if not adb:
        return {}
    rc, out = run([str(adb), "devices"])
    if rc != 0:
        return {}
    result = {}
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            result[parts[0]] = parts[1]
    return result


def boot_completed(adb, serial):
    rc, out = run([str(adb), "-s", serial, "shell", "getprop", "sys.boot_completed"])
    return rc == 0 and out.strip() == "1"


def avd_name_of(adb, serial):
    """反查 serial 对应的 AVD 名；拿不到时返回 None。

    优先读系统属性 ro.boot.qemu.avd_name：它只走 adb shell，不依赖 emulator
    console 的认证令牌。跨用户运行时（例如设备由 SYSTEM 起的、脚本以普通用户跑）
    `adb emu avd name` 会因为拿不到 ~/.emulator_console_auth_token 返回 KO，
    这正是「设备明明在线却认不出是哪台 AVD」的常见原因。
    """
    rc, out = run([str(adb), "-s", serial, "shell", "getprop", "ro.boot.qemu.avd_name"], timeout=15)
    if rc == 0 and out:
        line = out.strip().splitlines()[0].strip()
        if line:
            return line
    rc, out = run([str(adb), "-s", serial, "emu", "avd", "name"], timeout=15)
    if rc != 0 or not out:
        return None
    line = out.splitlines()[0].strip()
    if not line or line.upper().startswith("KO") or "unknown" in line.lower():
        return None
    return line


def serial_for_avd(adb, avd, devices=None):
    """把 AVD 名映射到 adb serial；找不到返回 None。"""
    devices = devices if devices is not None else adb_devices(adb)
    for serial, state in devices.items():
        if state == "device" and avd_name_of(adb, serial) == avd:
            return serial
    return None


def spawn_detached(cmd, log_path):
    """把子进程放到独立会话/进程组里，尽量让它活过父进程。"""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(log_path, "wb")
    kwargs = dict(stdout=handle, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if IS_WIN:
        detached = 0x00000008           # DETACHED_PROCESS
        new_group = 0x00000200          # CREATE_NEW_PROCESS_GROUP
        breakaway = 0x01000000          # CREATE_BREAKAWAY_FROM_JOB
        try:
            return subprocess.Popen(cmd, creationflags=detached | new_group | breakaway, **kwargs)
        except OSError:
            # 作业对象不允许 breakaway 时退回普通分离
            return subprocess.Popen(cmd, creationflags=detached | new_group, **kwargs)
    return subprocess.Popen(cmd, start_new_session=True, **kwargs)


def cmd_env(args):
    sdk = resolve_sdk(args.sdk)
    if sdk is None:
        fail("找不到 Android SDK：请设 ANDROID_HOME，或用 --sdk 指定")
    tools = sdk_tools(sdk)
    payload = {"sdk_root": str(sdk), "tools": {}}
    for name, path in tools.items():
        payload["tools"][name] = str(path) if path else None
    payload["avds"] = list_avds(tools["emulator"])
    payload["mobilecli"] = mobilecli_bin()
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_avds(args):
    sdk = resolve_sdk(args.sdk)
    emulator = sdk_tools(sdk)["emulator"] if sdk else None
    for name in list_avds(emulator):
        print(name)


def cmd_doctor(args):
    results = []

    def record(level, name, detail):
        results.append((level, name, detail))

    sdk = resolve_sdk(args.sdk)
    if sdk:
        record("PASS", "sdk-root", str(sdk))
    else:
        record("FAIL", "sdk-root", "未找到，请设 ANDROID_HOME 或 --sdk")

    tools = sdk_tools(sdk) if sdk else {}

    adb = tools.get("adb")
    if adb:
        rc, out = run([str(adb), "version"])
        first = out.splitlines()[0] if out else ""
        record("PASS" if rc == 0 else "FAIL", "adb", first or str(adb))
    else:
        record("FAIL", "adb", "缺少 platform-tools/adb")

    emulator = tools.get("emulator")
    if emulator:
        rc, out = run([str(emulator), "-version"], timeout=30)
        record("PASS" if rc == 0 else "FAIL", "emulator", (out.splitlines() or [""])[0])
    else:
        record("FAIL", "emulator", "缺少 emulator 组件")

    checker = tools.get("emulator_check")
    if checker:
        rc, out = run([str(checker), "accel"], timeout=30)
        usable = rc == 0 and "is installed and usable" in out
        record("PASS" if usable else "WARN", "acceleration", out.replace("\n", " ") or "无输出")
    else:
        record("WARN", "acceleration", "无法检测（缺 emulator-check）")

    if sdk:
        image = sdk / "system-images"
        record("PASS" if image.is_dir() else "WARN", "system-images",
               str(image) if image.is_dir() else "未装任何系统镜像")

    avds = list_avds(emulator)
    record("PASS" if avds else "WARN", "avd", ", ".join(avds) if avds else "还没有创建 AVD")

    cli = mobilecli_bin()
    if cli:
        rc, out = run([cli, "--version"], timeout=60)
        record("PASS" if rc == 0 else "FAIL", "mobilecli", out or cli)
    else:
        record("WARN", "mobilecli", "不在 PATH（npm install -g mobilecli@latest）")

    if shutil.which("node"):
        node_rc, node_out = run(["node", "--version"])
        record("PASS" if node_rc == 0 else "WARN", "node", node_out)
    else:
        record("WARN", "node", "未安装（mobilecli 需要 Node.js）")

    java = shutil.which("java")
    if java:
        java_rc, java_out = run([java, "-version"])
        record("PASS" if java_rc == 0 else "WARN", "java", (java_out.splitlines() or [""])[0])
    else:
        record("WARN", "java", "未安装（sdkmanager / avdmanager 需要 JDK 17+）")

    for level, name, detail in results:
        print(f"[{level:<4}] {name:<16} {detail}")

    hard_failures = [item for item in results if item[0] == "FAIL"]
    if hard_failures:
        print(f"\n{len(hard_failures)} 项阻塞，按 references/install.md 补齐后重跑 doctor。")
        return 1
    print("\n环境可用。下一步：python scripts/mobilecli.py boot --avd <avd-name>")
    return 0


def cmd_boot(args):
    sdk = resolve_sdk(args.sdk)
    if sdk is None:
        fail("找不到 Android SDK：请设 ANDROID_HOME，或用 --sdk 指定")
    tools = sdk_tools(sdk)
    emulator, adb = tools["emulator"], tools["adb"]
    if not emulator:
        fail("缺少 emulator 组件，先 sdkmanager 安装 emulator")
    if not adb:
        fail("缺少 platform-tools/adb")
    if args.avd not in list_avds(emulator):
        fail(f"AVD 不存在：{args.avd}（可用：{', '.join(list_avds(emulator)) or '无'}）")

    # 同一台 AVD 已经有活实例时绝不重复启动：否则会把「别人已就绪」误判成「0.1 秒启动完成」
    running = serial_for_avd(adb, args.avd)
    if running:
        if args.reuse:
            say(f"{args.avd} 已在运行（{running}），复用")
            print(json.dumps({
                "avd": args.avd,
                "device_id": args.avd,
                "adb_serial": running,
                "state": "online",
                "reused": True,
            }, ensure_ascii=False))
            return 0
        fail(f"{args.avd} 已在运行（serial={running}）；先 stop --avd {args.avd}，或加 --reuse 直接复用")

    # 显式绑定 console 端口：这样「在等哪台设备」是确定的。否则启动前就存在的
    # 其他设备会被误判成本次的成果（表现为「3 秒就启动完成」的假信号）。
    port = 5554
    while port < 5700 and f"emulator-{port}" in adb_devices(adb):
        port += 2
    if port >= 5700:
        fail("5554–5700 之间没有空闲的 emulator 端口")

    cmd = [str(emulator), "-avd", args.avd, "-port", str(port),
           "-no-audio", "-no-boot-anim", "-gpu", args.gpu]
    if not args.headed:
        cmd.append("-no-window")
    if getattr(args, "cold", False):
        # 冷启动：不复用也不保存快照，保证每次验证的初始状态一致
        cmd += ["-no-snapshot-load", "-no-snapshot-save"]

    log_path = Path(args.log_dir).expanduser() / f"{args.avd}.emulator.log"
    started = time.time()
    proc = spawn_detached(cmd, log_path)
    say(f"emulator pid={proc.pid} port={port} log={log_path}")

    deadline = started + args.timeout
    serial = f"emulator-{port}"
    ready = False
    while time.time() < deadline:
        if adb_devices(adb).get(serial) == "device" and boot_completed(adb, serial):
            ready = True
            break
        if proc.poll() is not None:
            tail = ""
            try:
                tail = log_path.read_text(encoding="utf-8", errors="replace")[-1500:]
            except OSError:
                pass
            fail(f"emulator 提前退出（code={proc.returncode}）\n{tail}")
        time.sleep(3)

    if not ready:
        fail(f"等待启动超时（{args.timeout}s）；serial={serial}，看 {log_path}")

    boot_seconds = round(time.time() - started, 1)
    say(f"boot_completed after {boot_seconds}s，预热 {args.warmup}s 等首帧…")
    time.sleep(args.warmup)

    print(json.dumps({
        "avd": args.avd,
        "device_id": args.avd,
        "adb_serial": serial,
        "state": "online",
        "boot_seconds": boot_seconds,
        "warmup_seconds": args.warmup,
    }, ensure_ascii=False))
    return 0


def cmd_wait(args):
    sdk = resolve_sdk(args.sdk)
    adb = sdk_tools(sdk)["adb"] if sdk else None
    if not adb:
        fail("找不到 adb")
    deadline = time.time() + args.timeout
    while time.time() < deadline:
        devices = adb_devices(adb)
        targets = []
        if args.device:
            resolved = args.device if args.device in devices else serial_for_avd(adb, args.device, devices)
            if resolved:
                targets = [resolved]
        else:
            targets = list(devices)
        for serial in targets:
            if devices.get(serial) == "device" and boot_completed(adb, serial):
                say(f"{serial} ready")
                return 0
        time.sleep(3)
    fail(f"等待设备就绪超时（{args.timeout}s）")


def cmd_shot(args):
    sdk = resolve_sdk(args.sdk)
    adb = sdk_tools(sdk)["adb"] if sdk else None
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)

    devices = adb_devices(adb) if adb else {}
    serial = args.serial
    if not serial and args.device:
        serial = args.device if args.device in devices else serial_for_avd(adb, args.device, devices)

    cli = mobilecli_bin()
    if cli and args.device:
        rc, text = run([cli, "screenshot", "--device", args.device, "-o", str(out)], timeout=120)
        if rc == 0 and out.exists():
            size = out.stat().st_size
            say(f"{out} {size} bytes")
            if size < BLANK_PNG_THRESHOLD and not args.allow_blank:
                fail(f"截图只有 {size} bytes，疑似纯黑未绘制帧；等 10–15 秒重试，或加 --allow-blank")
            return 0
        say(f"mobilecli 截图失败，回退 adb screencap（{text or rc}）")

    if not adb:
        fail("找不到 adb，无法截图")
    if not serial:
        fail("定位不到目标设备：给 --device（AVD 名）或 --serial")
    serial_args = ["-s", serial]
    try:
        with open(out, "wb") as handle:
            proc = subprocess.run(
                [str(adb)] + serial_args + ["exec-out", "screencap", "-p"],
                stdout=handle, stderr=subprocess.PIPE, timeout=120,
            )
    except subprocess.TimeoutExpired:
        fail("screencap 超时")
    if proc.returncode != 0:
        fail(f"screencap 失败：{proc.stderr.decode('utf-8', 'replace')[:400]}")
    size = out.stat().st_size
    say(f"{out} {size} bytes")
    if size < BLANK_PNG_THRESHOLD and not args.allow_blank:
        fail(f"截图只有 {size} bytes，疑似纯黑未绘制帧；等 10–15 秒重试，或加 --allow-blank")
    return 0


def cmd_stop(args):
    sdk = resolve_sdk(args.sdk)
    tools = sdk_tools(sdk) if sdk else {}
    adb = tools.get("adb")
    devices = adb_devices(adb) if adb else {}

    serial = args.serial
    if not serial and args.avd:
        serial = args.avd if args.avd in devices else serial_for_avd(adb, args.avd, devices)

    cli = mobilecli_bin()
    stopped = False

    if cli and args.avd:
        rc, out = run([cli, "device", "shutdown", "--device", args.avd], timeout=120)
        if rc == 0:
            stopped = True
            say((out or "shutdown ok").replace("\n", " "))

    if not stopped and adb and serial:
        run([str(adb), "-s", serial, "emu", "kill"], timeout=60)
        stopped = True
        say(f"adb -s {serial} emu kill")

    if not stopped:
        fail("没有可关停的目标：确认设备在线，或同时给 --avd 与 --serial")
    time.sleep(3)
    if adb:
        left = adb_devices(adb)
        say("剩余设备：" + (", ".join(f"{k}({v})" for k, v in left.items()) or "无"))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mobilecli.py",
        description="Android SDK / AVD / mobilecli 驱动助手（纯标准库，跨平台）",
    )
    parser.add_argument("--sdk", help="Android SDK 根目录；默认按 ANDROID_HOME → ANDROID_SDK_ROOT → 平台默认路径探测")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("env", help="打印 SDK 路径、工具位置、AVD 与 mobilecli 位置（JSON）")
    sub.add_parser("avds", help="列出 AVD 名称，一行一个")
    sub.add_parser("doctor", help="逐项体检并输出 PASS/FAIL/WARN")

    boot = sub.add_parser("boot", help="无头启动 AVD 并等到可以截图")
    boot.add_argument("--avd", required=True, help="AVD 名称")
    boot.add_argument("--gpu", default="swiftshader_indirect", help="GPU 模式，无头场景建议 swiftshader_indirect")
    boot.add_argument("--reuse", action="store_true", help="该 AVD 已在运行时直接复用，不重复启动")
    boot.add_argument("--cold", action="store_true", help="冷启动：不复用也不保存快照，保证每次验证初始状态一致")
    boot.add_argument("--headed", action="store_true", help="显示模拟器窗口（需要桌面会话）")
    boot.add_argument("--warmup", type=int, default=15, help="boot_completed 后再等的秒数，等首帧（默认 15）")
    boot.add_argument("--timeout", type=int, default=300, help="总超时秒数（默认 300）")
    boot.add_argument("--log-dir", default=".", help="emulator 日志目录（默认当前目录）")

    wait = sub.add_parser("wait", help="等待已有设备就绪")
    wait.add_argument("--device", help="adb serial；省略则等任意一台")
    wait.add_argument("--timeout", type=int, default=300)

    shot = sub.add_parser("shot", help="截图并校验不是纯黑")
    shot.add_argument("--out", required=True, help="输出 PNG 路径")
    shot.add_argument("--device", help="mobilecli 的设备 id（模拟器用 AVD 名）")
    shot.add_argument("--serial", help="adb serial，回退 screencap 时使用")
    shot.add_argument("--allow-blank", action="store_true", help="允许小于阈值的疑似纯黑图")

    stop = sub.add_parser("stop", help="关停设备并释放资源")
    stop.add_argument("--avd", help="AVD 名称（作为 mobilecli 设备 id）")
    stop.add_argument("--serial", help="adb serial，回退 emu kill 时使用")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    handlers = {
        "env": cmd_env,
        "avds": cmd_avds,
        "doctor": cmd_doctor,
        "boot": cmd_boot,
        "wait": cmd_wait,
        "shot": cmd_shot,
        "stop": cmd_stop,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
