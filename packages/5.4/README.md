# SSH Relay Pro 5.4 · Windows x64 整合包

本目录存放 5.4 的自包含分发包与校验清单。整合包已内置 Electron 44.8.0 运行时、全部生产依赖、WinSW 2.12.0 服务宿主与应用源码，目标机器无需安装 Node.js / npm。

| 文件 | 说明 |
| --- | --- |
| `SSHRelayPro-5.4-win32-x64.zip` | 自包含整合包（Git LFS）；解压后运行 `Start.cmd` |
| `SSHRelayPro-5.4-win32-x64.zip.sha256` | 单行 SHA256 校验文件 |
| `SHA256SUMS` | 本目录全部产物的校验值 |
| `PACKAGE.json` | 打包清单：版本、运行时、来源提交、源码文件哈希、是否含凭据 |

## 安装

推荐使用仓库根目录的一键部署脚本，会自动下载、校验、解压、安装后台服务并创建快捷方式：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install\Deploy-SSHRelayPro.ps1
```

手动安装：

1. 校验：`Get-FileHash .\SSHRelayPro-5.4-win32-x64.zip -Algorithm SHA256`，与 `.sha256` 一致。
2. 解压到固定目录（安装后台服务后不要移动）。
3. 运行 `Start.cmd` 打开界面；需要开机后台时运行 `Install-Services.cmd`，确认一次 UAC。
4. `MCP.cmd` 提供 stdio MCP 服务，`Generate-MCP.cmd` 生成当前路径的 `MCP-CONFIG.json`。

## 校验值

`SHA256SUMS` 由打包脚本生成；发布 Release 时同步上传 `.zip`、`.zip.sha256` 与部署脚本，便于离线核对。

## 说明

- 整合包不包含个人 profile、配对码、设备密钥或日志。
- 启动事件中的 `runtime_image_label` exitCode 5 是非致命的图标标签元数据告警。
- 5.4 只连接 5.4；不要与 5.7 / 5.8 的服务或配置混用。
