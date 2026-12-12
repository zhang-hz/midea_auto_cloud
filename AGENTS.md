# AGENTS.md — 仓库协作约束

本文件对在本仓库中工作的所有 agent 生效。

## 真实 Home Assistant 环境：严格只读

- 生产环境：`192.168.8.5`（HAOS，用户 `root`）。
- **必须视为严格只读环境。**
- 凭据只在运行时通过环境变量/会话注入；**禁止**把密码、token、SN、设备 ID 等写入仓库、提交、脚本或日志文件。

### 允许

- `ls`、`cat`、`head`、`tail`、`grep`、`find`、`stat`、`du`
- 读取 `/config`、`/config/.storage`、`/config/home-assistant.log*`、`/config/midea_debug/**`
- 只读 SQLite 查询（`sqlite3 -readonly`）

### 禁止

- 任何写操作：`rm`、`mv`、`cp`、`touch`、`sed -i`、`tee`、重定向写文件、`chmod`、`chown`
- 修改 `/config` 下任何文件（包括 `.storage/core.config_entries`、`custom_components/**`、`midea_debug/**`）
- 修改集成选项/配置条目，调用 HA 服务，执行 `ha` 的写命令
- reload/restart HA，HACS 更新/安装/卸载，docker 容器写操作
- 在真实 HA 环境运行测试、脚本或修复

### 需要变更时

1. 只在本地仓库准备代码/补丁并跑本地测试；
2. 向用户说明改动和验证步骤；
3. 由用户在生产 HA 上手动应用；agent 不得代改。

## 代码与推送

- 本地改动必须通过 `compileall`、相关单测和 lint。
- 未经用户明确要求，不 commit、不 push、不改版本号。
- 不提交 `.storage`、调试报文、真实设备信息或凭据。

## 调试数据

- `midea_debug/**` 可能包含 SN、设备 ID、原始报文；只用于分析，不进入仓库。
