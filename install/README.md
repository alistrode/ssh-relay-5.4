# 一键下载部署 · SSH Relay Pro 5.4

本目录提供从 GitHub 组织仓库直接下载并落地安装的脚本。默认安装 Windows x64 自包含整合包（约 186 MB），**无需预装 Node.js / npm**。

## 一键部署

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install\Deploy-SSHRelayPro.ps1
```

或双击 `一键下载部署.cmd`。

脚本依次执行：

1. 从 `alistrode/ssh-relay-5.4` 的 Release（失败时回退到仓库 LFS 直链）下载 `SSHRelayPro-5.4-win32-x64.zip`
2. 用内置 SHA256 与仓库 `SHA256SUMS` 双重校验，不一致立即终止
3. 解压到安装目录（默认 `%LOCALAPPDATA%\Programs\SSH Relay Pro 5.4`）
4. 调用程序自身的开机服务安装模块，注册 `SSHRelayPro-near` / `SSHRelayPro-far`（一次 UAC）
5. 创建桌面快捷方式并启动界面

## 参数

| 参数 | 作用 |
| --- | --- |
| `-InstallDir <路径>` | 指定安装目录 |
| `-Version 5.4.0` | 指定 Release 标签 |
| `-SkipServices` | 不安装 SYSTEM 后台服务，只解压并启动界面 |
| `-NoLaunch` | 部署完成后不启动界面 |
| `-Force` | 覆盖已存在的安装目录（先停止并移除旧服务） |
| `-Offline <zip 路径>` | 跳过下载，直接使用本地整合包（仍执行校验） |

## 卸载后台服务

```powershell
& "$env:LOCALAPPDATA\Programs\SSH Relay Pro 5.4\Uninstall-Services.cmd"
```

卸载只移除服务注册，保留 `%USERPROFILE%\.ssh-relay-pro` 中的配对与配置。
