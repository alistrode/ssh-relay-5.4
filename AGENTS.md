# 5.4 仓库范围与上传规则

本仓库只承载 SSH Relay Pro 5.4 的源码、文档与自包含分发包。5.4 的配置目录、快捷方式、后台服务名与协议均独立，只与 5.4 互相连接。

## 边界

- 不得把 5.7 / 5.8 / 6.0 的中继、请求账本、服务名或配置迁移进本仓库，也不得占用、关闭或覆盖这些版本在本机的进程、服务、端口与数据。
- 不修改 `D:\ssh-relay-5.4` 之外的已安装目录；所有运行与验证使用独立 profile。
- 不提交个人 profile、日志、配对码、设备密钥、诊断导出或任何用户私密状态（`.gitignore` 已排除 `data/`、`dist/`、`/vendor/`、日志与缓存）。
- 上游私密源码位于 `trlstdin/rororororo` 的 `5.4` 分支；本仓库是组织内可交付副本，提交前确认不含私密状态。

## 分发规则

- 可运行包必须随源码提交到 `packages/5.4/`，命名 `SSHRelayPro-5.4-<platform>-<arch>.zip`，并使用 Git LFS（见 `.gitattributes`）。
- 每个包同时提交：`.sha256` 校验文件、`SHA256SUMS`、`PACKAGE.json` 清单（版本、运行时、来源提交、源码文件哈希、是否含凭据）。
- 一键部署脚本必须校验 SHA256 后才能解压与安装；校验失败立即终止。
- 不把大文件直接以普通 Git 对象提交；单文件超过 100 MB 必须走 LFS 或 Release 附件。

## 构建与验证

- 构建：`npm ci` 后 `npm run build`（esbuild，输出 `dist/start.cjs`、`dist/near.cjs`）。
- 打整合包：`python scripts/package-integrated.py --electron <electron zip> --out <目录>`。
- 验证：`npm run test:relay`、`npm run test:pro`；包级验证用 `SSHRelayPro.exe --observe-only --no-shortcuts --diagnostic-check --profile-dir <隔离目录>`，需要完整 UI 验收时用 `--ui-smoke --no-shortcuts`。

## 发布

- 版本分支 `main`；发布标签 `v5.4.0` 附整合包、校验文件与部署脚本。
- 发布后同步 `alistrode/project-index` 与本组织的项目导航，保持“分发形态 / 上传进度”描述与实际一致。
