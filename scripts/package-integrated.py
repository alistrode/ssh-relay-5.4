#!/usr/bin/env python3
"""Build the self-contained SSH Relay Pro 5.4 package.

Windows layout matches the earlier 5.3 unified package: pinned Electron runtime
at the package root (`electron.exe` renamed to `SSHRelayPro.exe`), application
files under `resources/app`, production dependencies and the WinSW service host
bundled. Linux layout uses the same structure with `ssh-relay-pro` and a tar.gz
archive.

Usage:
  python scripts/package-integrated.py --platform win32 \
      --electron <electron-v44.8.0-win32-x64.zip> --out <output directory>
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "5.4"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def production_modules() -> set:
    npm = "npm.cmd" if os.name == "nt" else "npm"
    listing = subprocess.run(
        [npm, "ls", "--omit=dev", "--all", "--parseable"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    modules = set()
    for line in listing.stdout.splitlines():
        try:
            parts = Path(line).resolve().relative_to(ROOT / "node_modules").parts
        except ValueError:
            continue
        if parts:
            modules.add(str(Path(*parts[:2] if parts[0].startswith("@") else parts[:1])))
    return modules


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", choices=["win32", "linux"], required=True)
    parser.add_argument("--electron", type=Path, required=True,
                        help="official Electron zip for the pinned version")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keep-folder", action="store_true")
    args = parser.parse_args()

    pins = json.loads((ROOT / "assets/pro-runtime-inputs.json").read_text(encoding="utf-8"))
    runtime = next(item for item in pins["electron"]["files"] if item["platform"] == args.platform)
    if digest(args.electron) != runtime["sha256"]:
        raise SystemExit("Electron checksum mismatch")

    name = f"SSHRelayPro-{VERSION}-{args.platform}-x64"
    args.out.mkdir(parents=True, exist_ok=True)
    folder = args.out / name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)

    with zipfile.ZipFile(args.electron) as archive:
        archive.extractall(folder)
        if args.platform == "linux":
            for entry in archive.infolist():
                if (entry.external_attr >> 16) & 0o111:
                    (folder / entry.filename).chmod(0o755)
    binary = folder / ("SSHRelayPro.exe" if args.platform == "win32" else "ssh-relay-pro")
    (folder / ("electron.exe" if args.platform == "win32" else "electron")).rename(binary)
    (folder / "resources/default_app.asar").unlink(missing_ok=True)

    app = folder / "resources/app"
    app.mkdir(parents=True)
    for directory in ["src", "desktop", "assets", "launchers", "profiles", "scripts"]:
        source = ROOT / directory
        if source.exists():
            shutil.copytree(
                source, app / directory,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.log", "data"),
            )
    for filename in ["package.json", "package-lock.json"]:
        shutil.copy2(ROOT / filename, app / filename)

    modules = production_modules()
    for module in sorted(modules):
        shutil.copytree(
            ROOT / "node_modules" / module, app / "node_modules" / module,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("test", "tests", "__tests__", ".github",
                                          "benchmarks", "examples", "*.map", "*.ts"),
        )

    if args.platform == "win32":
        winsw = ROOT / "vendor/WinSW-x64.exe"
        if not winsw.exists():
            raise SystemExit("vendor/WinSW-x64.exe is required for the Windows package")
        if digest(winsw) != pins["winsw"]["sha256"]:
            raise SystemExit("WinSW checksum mismatch")
        (app / "vendor").mkdir()
        shutil.copy2(winsw, app / "vendor/WinSW-x64.exe")

        profile = "%USERPROFILE%\\.ssh-relay-pro"
        (folder / "Start.cmd").write_bytes(
            ("@echo off\r\nsetlocal DisableDelayedExpansion\r\n"
             "set \"ELECTRON_RUN_AS_NODE=\"\r\n"
             "start \"\" \"%~dp0SSHRelayPro.exe\" --profile-dir \"" + profile + "\" %*\r\n").encode("utf-8"))
        (folder / "Restart.cmd").write_bytes(
            ("@echo off\r\nsetlocal DisableDelayedExpansion\r\n"
             "set \"ELECTRON_RUN_AS_NODE=\"\r\n"
             "taskkill /IM SSHRelayPro.exe /F >nul 2>&1\r\n"
             "start \"\" \"%~dp0SSHRelayPro.exe\" --profile-dir \"" + profile + "\" %*\r\n").encode("utf-8"))
        for filename, script in [("MCP.cmd", "src\\mcp.cjs"), ("CLI.cmd", "src\\pro\\cli.cjs")]:
            (folder / filename).write_bytes(
                ("@echo off\r\nsetlocal DisableDelayedExpansion\r\nset ELECTRON_RUN_AS_NODE=1\r\n"
                 "\"%~dp0SSHRelayPro.exe\" \"%~dp0resources\\app\\" + script + "\" %*\r\n").encode("utf-8"))
        (folder / "Install-Services.cmd").write_bytes(
            ("@echo off\r\nsetlocal DisableDelayedExpansion\r\nset ELECTRON_RUN_AS_NODE=1\r\n"
             "\"%~dp0SSHRelayPro.exe\" \"%~dp0resources\\app\\scripts\\install-services.cjs\" "
             "--profile-dir \"" + profile + "\" %*\r\n"
             "if errorlevel 1 pause\r\n").encode("utf-8"))
        (folder / "Uninstall-Services.cmd").write_bytes(
            ("@echo off\r\nsetlocal DisableDelayedExpansion\r\nset ELECTRON_RUN_AS_NODE=1\r\n"
             "\"%~dp0SSHRelayPro.exe\" \"%~dp0resources\\app\\scripts\\uninstall-services.cjs\" "
             "--profile-dir \"" + profile + "\" %*\r\n"
             "if errorlevel 1 pause\r\n").encode("utf-8"))
    else:
        for filename in ["Start.sh", "Restart.sh"]:
            (folder / filename).write_text(
                "#!/bin/sh\nset -eu\nROOT=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
                "unset ELECTRON_RUN_AS_NODE\nexec \"$ROOT/ssh-relay-pro\" --profile-dir \"$HOME/.ssh-relay-pro\" \"$@\"\n")
            (folder / filename).chmod(0o755)
        for filename, script in [("MCP.sh", "src/mcp.cjs"), ("CLI.sh", "src/pro/cli.cjs")]:
            (folder / filename).write_text(
                "#!/bin/sh\nset -eu\nROOT=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
                "export ELECTRON_RUN_AS_NODE=1\nexec \"$ROOT/ssh-relay-pro\" \"$ROOT/resources/app/" + script + "\" \"$@\"\n")
            (folder / filename).chmod(0o755)
        (folder / "Install-Services.sh").write_text(
            "#!/bin/sh\nset -eu\nROOT=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
            "ELECTRON_RUN_AS_NODE=1 exec \"$ROOT/ssh-relay-pro\" \"$ROOT/resources/app/scripts/install-services.cjs\" \"$@\"\n")
        (folder / "Install-Services.sh").chmod(0o755)

    (folder / "Generate-MCP.cjs").write_text(
        'const fs=require("node:fs"),path=require("node:path");'
        'fs.writeFileSync(path.join(__dirname,"MCP-CONFIG.json"),JSON.stringify({mcpServers:{'
        '"ssh-relay":{command:path.join(__dirname,process.platform==="win32"?"SSHRelayPro.exe":"ssh-relay-pro"),'
        'args:[path.join(__dirname,"resources/app/src/mcp.cjs")],env:{ELECTRON_RUN_AS_NODE:"1"}}}},null,2)+"\\n");'
        'console.log("MCP-CONFIG.json generated");\n', encoding="utf-8")
    if args.platform == "win32":
        (folder / "Generate-MCP.cmd").write_bytes(
            ("@echo off\r\nsetlocal\r\nset ELECTRON_RUN_AS_NODE=1\r\n"
             "\"%~dp0SSHRelayPro.exe\" \"%~dp0Generate-MCP.cjs\"\r\npause\r\n").encode("utf-8"))
    else:
        (folder / "Generate-MCP.sh").write_text(
            "#!/bin/sh\nset -eu\nROOT=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
            "ELECTRON_RUN_AS_NODE=1 exec \"$ROOT/ssh-relay-pro\" \"$ROOT/Generate-MCP.cjs\"\n")
        (folder / "Generate-MCP.sh").chmod(0o755)

    (folder / "README.txt").write_text(
        "SSH Relay Pro 5.4 - Windows x64 整合包\n"
        "======================================\n\n"
        "运行 Start.cmd 打开控制台，或双击 Install-Services.cmd 安装开机后台服务（一次 UAC 确认）。\n"
        "无需安装 Node.js 或 npm；Electron 44.8.0 与全部生产依赖已内置。\n\n"
        "首次使用：\n"
        "1. 在界面中打开“连接其他电脑”和/或“允许其他电脑连接本机”。\n"
        "2. 远端生成一次性配对码，近端输入后建立固定主机身份的 SSH 连接。\n"
        "3. 关闭窗口只隐藏到托盘，后台保持运行；退出托盘图标才会停止本机角色。\n\n"
        "CLI.cmd 调用本机后台接口；MCP.cmd 以 stdio 方式提供 MCP 工具；\n"
        "Generate-MCP.cmd 生成当前路径的 MCP-CONFIG.json，供 AI 客户端接入。\n\n"
        "程序目录安装后台服务后不要移动；移动后需要重新运行 Install-Services.cmd。\n"
        "本包不包含个人配置、配对码、设备密钥或日志。\n",
        encoding="utf-8")

    source_hash = {}
    for directory in ["src", "desktop", "launchers", "scripts", "profiles", "assets"]:
        base = app / directory
        if not base.exists():
            continue
        for item in sorted(base.rglob("*")):
            if item.is_file() and "__pycache__" not in item.parts:
                source_hash[str(item.relative_to(app)).replace("\\", "/")] = digest(item)

    manifest = {
        "name": name,
        "version": VERSION,
        "platform": args.platform,
        "architecture": "x64",
        "kind": "self-contained-desktop-integrated",
        "runtime": runtime,
        "runtimeBundled": True,
        "serviceHost": pins["winsw"] if args.platform == "win32" else None,
        "dependencies": "production node_modules copied from package-lock install",
        "sourceCommit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "builtAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sourceFilesSHA256": source_hash,
        "lockfileSHA256": digest(app / "package-lock.json"),
        "credentialsIncluded": False,
        "privateStateIncluded": False,
    }
    (folder / "PACKAGE.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.platform == "win32":
        archive = args.out / (name + ".zip")
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
            for item in sorted(folder.rglob("*")):
                if item.is_file():
                    zf.write(item, str(Path(name) / item.relative_to(folder)))
    else:
        archive = args.out / (name + ".tar.gz")
        with tarfile.open(archive, "w:gz", compresslevel=1) as tar:
            tar.add(folder, arcname=name)
    (args.out / (archive.name + ".sha256")).write_text(
        digest(archive) + "  " + archive.name + "\n", encoding="ascii")

    if not args.keep_folder:
        shutil.rmtree(folder)

    print(json.dumps({
        "archive": str(archive),
        "sha256": digest(archive),
        "bytes": archive.stat().st_size,
        "files": len(source_hash),
        "modules": len(modules),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
