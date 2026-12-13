# 远程电脑连接器 5.4 · SSH Relay Pro 5.4

在一台电脑上通过配对码连接另一台电脑，建立固定主机身份的 SSH 中继连接，并把远程命令、会话、任务与文件操作暴露给 AI 客户端（MCP）或本机 CLI。桌面界面与后台 Agent 一起运行，关闭窗口后后台继续保持连接。

本仓库是 5.4 的源码与自包含分发包仓库。5.4 的配置、快捷方式、服务名与协议均独立，只连接 5.4，不与 3.0 / 5.7 / 5.8 混用。

## 主要功能

- **双向连接：**同一程序内分别开关“连接其他电脑”（近端）和“允许其他电脑连接本机”（远端），两侧可同时启用。
- **配对与固定身份：**远端生成一次性配对码，近端输入后完成配对；之后保留设备身份与密钥，正常断线自动重连，不重复要求配对码。
- **并发设备槽位：**近端最多同时连接 5 台，远端最多允许 5 台已授权电脑同时操作；断开某一台只影响该连接，授权记录保留。
- **后台常驻：**关闭窗口只隐藏到托盘，后台连接不中断；Windows 可安装 SYSTEM 后台服务（首次一次 UAC），开机自动运行，界面登录后自动复用同一后台。
- **远程操作：**命令执行（stdout/stderr/退出码）、持久终端会话、任务与操作查询/取消、SFTP 文件上传下载、端口转发。
- **MCP 与 CLI：**内置 37 个 MCP 工具（`src/mcp/catalog.js`），可用 `MCP.cmd` 以 stdio 方式接入 AI 客户端；`CLI.cmd` 直接调用本机后台接口。
- **诊断：**可选脱敏诊断导出、启动阶段日志、后台状态与系统实际设置核对。

## 下载与一键部署（推荐）

Windows x64 自包含整合包：**Electron 44.8.0 运行时、全部生产依赖、WinSW 服务宿主均已内置，无需安装 Node.js 或 npm。**

一键下载并部署（下载 → SHA256 校验 → 解压 → 安装后台服务 → 桌面快捷方式 → 启动）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install\Deploy-SSHRelayPro.ps1
```

也可以直接双击仓库中的 `install\一键下载部署.cmd`。

- 默认安装目录：`%LOCALAPPDATA%\Programs\SSH Relay Pro 5.4`
- 后台服务安装会请求一次 UAC；加 `-SkipServices` 可只解压并启动界面，稍后在界面 “启动与后台” 中安装。
- `-InstallDir` 可指定目录；`-Force` 覆盖已存在目录；`-NoLaunch` 只部署不启动。
- 部署时校验整合包 SHA256，校验失败立即停止，不安装任何文件。

手动方式：下载 [packages/5.4](packages/5.4) 中的 `SSHRelayPro-5.4-win32-x64.zip`，按其中的 `README.txt` 运行 `Start.cmd`；需要开机后台时再运行 `Install-Services.cmd`。

## 首次使用

1. 两台电脑都安装并启动 SSH Relay Pro 5.4。
2. 在要被连接的一方打开“允许其他电脑连接本机”，点击“生成配对码”。
3. 在操作方打开“连接其他电脑”，输入配对码并点击“配对并记住”。
4. 状态显示在线后，即可在本机界面、`CLI.cmd` 或 AI 客户端中操作远端。
5. 关闭窗口只是隐藏到托盘；需要彻底停止时使用托盘菜单或对应功能的开关。

## 目录

| 路径 | 说明 |
| --- | --- |
| `src/pro/` | 近端/远端 Agent、配对、会话、任务、文件传输、后台守护与开机服务 |
| `src/mcp/` | MCP 服务、37 个工具目录与处理器 |
| `desktop/` | Electron 主进程、渲染界面与快捷方式 |
| `launchers/` | 便携入口与启动器脚本 |
| `profiles/` | 示例连接配置（不含密钥） |
| `scripts/` | 打包、运行、诊断与服务安装辅助脚本 |
| `tests/` | 单元与集成测试 |
| `docs/` | 端到端设计、开发交接、来源清单与部署记录 |
| `packages/5.4/` | 5.4 Windows x64 整合包、清单与校验值 |
| `install/` | 一键下载部署脚本 |

## 从源码运行与构建

需要 Node.js ≥ 22。

```powershell
npm ci
npm run build        # esbuild 生成 dist/start.cjs 与 dist/near.cjs
.\Start-Dev.cmd      # 以开发模式启动桌面界面
```

测试：

```powershell
npm run test:relay
npm run test:pro
```

重新生成整合包（需要 Electron `44.8.0` Windows x64 官方 zip，SHA256 见 `assets/pro-runtime-inputs.json`）：

```powershell
python scripts/package-integrated.py --electron <electron-v44.8.0-win32-x64.zip> --out <输出目录>
```

## 来源

- SSH Relay 系列延续开发；部分 MCP 工具定义与辅助代码继承 MCP SSH Manager（MIT），来源清单见 `docs/MCP-SOURCE-PROVENANCE.json`。
- 内置第三方运行时与依赖：Electron 44.8.0、WinSW 2.12.0、ssh2 1.17.0、mqtt 5.16.1、`@modelcontextprotocol/sdk`、zod 等，许可见各依赖包及整合包内 `LICENSE`、`LICENSES.chromium.html`。
- 本项目未复制 5.7 / 5.8 的中继或账本实现。

## 使用注意

- 配对码等同于一次性授权凭据，只交给可信使用者；执行删除、部署、重启等有副作用的命令前先确认目标主机。
- 断线后先查询原操作结果再决定是否重试，避免重复执行有副作用的命令。
- 安装 SYSTEM 后台服务后不要移动程序目录；移动后需重新运行 `Install-Services.cmd`。
- 本仓库与整合包不包含个人配置、配对码、设备密钥或日志；这些只保留在本机私有目录 `%USERPROFILE%\.ssh-relay-pro`。

## 已知限制

- 本次上传提供 Windows x64 整合包；Linux 需在 Linux 上从源码构建（打包脚本支持 `--platform linux`，需对应 Electron 官方 zip）。
- 启动事件 `runtime_image_label` 返回 exitCode 5 属于图标标签元数据写入的非致命告警，不影响功能。
- 5.4 与 5.7 / 5.8 的协议、服务名和配置目录均独立，不能互相连接。
