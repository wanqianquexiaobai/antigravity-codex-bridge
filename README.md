# Antigravity → Codex（WSL）

让 Antigravity 中的 Gemini 负责创意、设计、拆任务和验收，通过 MCP 调用 WSL 中的 Codex CLI，完成实现、修复与测试。插件可以共用终端里的 CLI，并使用独立的配置和登录。

这是一套个人协作工具，非 Google 或 OpenAI 官方项目。仓库只包含程序、安装脚本与协作规则；每台电脑都需要自行登录 Codex。

```text
你 → Antigravity / Gemini → codex-worker MCP → WSL / Codex CLI → 项目文件
                          ← 进度、报告、验证结果 ←
```

## 对话与报告

Antigravity 默认发现两个工具。Gemini 提交任务后，桥接服务在本机等待 Codex。命令执行、文件变更、用量和重试事件留在本机。Codex 需要答复时，桥接服务返回问题。任务结束时，同一次调用返回报告。

<a id="deploy-with-codex"></a>

## 让 Codex 帮你部署

在另一台电脑本地运行的 Codex 桌面端或 CLI 中，复制发送下面这段完整提示词即可：

```text
请把这个项目部署到这台电脑：
https://github.com/wanqianquexiaobai/antigravity-codex-bridge

先检查本机的 WSL 和 Antigravity 环境，再按照 README 实际完成安装、配置和连接验证。使用独立的 Codex 执行环境，保留已有的 Codex 登录和其他 MCP 配置。

需要我登录账号或完成系统授权时，提示我操作。完成后确认 Antigravity 能调用 codex-worker，并说明验证结果。
```

Codex 的账号登录仍需要你在浏览器里完成一次。也可以按照下面的步骤手动安装。

## 准备条件

- Windows 上已有 WSL 2，并安装 Debian 或 Ubuntu；使用普通 Linux 用户。
- 已安装并登录 Antigravity，能使用 Gemini。
- 具备可以登录 Codex CLI 的账号，并能访问依赖下载站点和模型服务。
- 安装命令在 WSL 终端执行，不是在 PowerShell 中执行。

在 WSL 内准备系统工具：

```bash
sudo apt update
sudo apt install -y curl ca-certificates git ripgrep tar util-linux
```

## 在新电脑上安装

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/wanqianquexiaobai/antigravity-codex-bridge.git
cd antigravity-codex-bridge
bash install.sh
```

安装脚本会下载独立的 uv、Python、MCP SDK 和 Codex CLI，生成本机路径，并合并 Windows 与 WSL 两侧的 Antigravity 配置。默认安装在 `~/.local/share/antigravity-codex`（设置了 `XDG_DATA_HOME` 时使用该目录），不会替换日常使用的 Codex 配置，也不会复制旧电脑的登录信息。现有配置修改前会备份。

如已在 WSL 终端安装 Codex CLI，可让插件共用它，节省一份 CLI 的空间。将下方路径换成终端中 `command -v codex` 所显示的绝对路径。插件仍使用自己的登录和配置，后续安装更新会沿用选定的 CLI。

```bash
bash install.sh --codex-bin "$HOME/.local/bin/codex"
```

如果 Windows 用户目录无法自动识别，手动指定：

```bash
bash install.sh --windows-home /mnt/c/Users/YOUR_WINDOWS_NAME
```

如果 Antigravity 确实只在 WSL 内运行：

```bash
bash install.sh --wsl-only
```

完成安装后，运行终端末尾打印的登录命令。默认位置为：

```bash
~/.local/share/antigravity-codex/bin/codex-worker login --device-auth
```

按提示在浏览器中完成登录。不要把 `auth.json`、登录目录或一次性登录码提交到仓库。

## 验证连接

在 Antigravity 重新加载 `codex-worker`，确认工具列表显示 `codex_submit` 和 `codex_chat`。从仓库目录运行以下命令，可检查实际 MCP 连接和 Codex 登录状态。

```bash
~/.local/share/antigravity-codex/venv/bin/python scripts/doctor.py
```

## 日常使用

在 Antigravity 中打开项目，直接描述需求即可。安装器添加了始终生效的分工规则：软件实现、修复和代码审查优先交给 Codex；纯创意讨论、方案交流和普通问答由 Gemini 完成。也可以使用 `/codex-delegate` 显式调用。

分工依赖模型遵循规则，并非强制转发所有请求。如果 Gemini 忘记委派，提醒它“把实现交给 Codex，按既定流程跟进并验收”。不需要提前打开一个 Codex CLI 窗口。

Gemini 必须把目标、上下文、文件路径、限制和验收标准写入任务。它的聊天记录和图片不会自动传给 Codex。Codex 返回后，Gemini 应检查实际测试证据；需要调整时继续同一个 Codex 会话。

| MCP 工具 | 用途 |
| --- | --- |
| `codex_submit` | 提交任务，或用 `continue_from` 续接已结束的任务。返回问题、简短近况或最终报告。 |
| `codex_chat` | 等待同一任务、回答问题、补充要求、取消，或按需读取完整报告。 |

每次调用最多等待 5 分钟。Codex 提问或任务结束会提前返回。等待到期时，服务最多附上最近一条新的 Codex 发言，最长 320 字符。下次跟进传回 `cursor`。短任务可以在提交调用中直接拿到报告。关闭对话后，任务可在 WSL 中继续运行，完成后不会主动唤醒 Antigravity。

在 Antigravity 中说「用快速模式和 high 思考强度审查这个项目」，即可传入 `fast_mode=true` 和 `reasoning_effort="high"`。模型可用 `model` 指定。新任务省略这些参数会使用默认设置。续接任务沿用原设置，传 `fast_mode=false` 可改用标准速度。快速模式可能增加额度消耗。

## 工作范围与限制

- 强制一次只有一个活动任务，包括运行、等待回答和退避重试。额外提交会被拒绝，不自动排队。单任务默认 30 分钟，可指定 1–120 分钟；重试和等待回答都使用同一个总时限。
- 分析使用 `read-only`；已授权的代码修改使用 `workspace-write`。保留 Codex 自身的执行隔离，不使用完全跳过权限控制的选项。
- `succeeded` 仅表示模型完成这一轮，不能据此认定所有测试通过。
- 默认项目范围是 Linux 用户目录，以及能找到的 Windows `Documents` 目录。应传入其中的具体项目目录，不能直接把主目录、允许范围的根目录或应用配置目录作为工作区。
- 允许根目录用于校验工作目录，不是完整的文件读取隔离；实际执行权限仍由 Codex 控制。只向代理提供任务所需的信息。
- 使用同一账号时，多个 Codex 客户端可能共享账号额度。避免手动 Codex 和委派任务同时修改同一份文件；并行工作时使用不同工作副本。
- MCP 连接断开后任务继续运行，待回答的问题也保存在本机。工作进程异常退出时，下一次查询可在原时限与重试预算内恢复。电脑关机或 WSL 停止期间不能执行；超时、取消、预算耗尽后不会继续自动重试。
- Node、Java、项目依赖等仍需根据具体项目安装。本工具只准备桥接服务与 Codex 的运行环境。

## 提问、重试与上下文预算

Gemini 的协作 skill 已覆盖以下流程，日常不需要你手工调用工具。

收到 `questions` 时，用 `codex_chat(job_id, question_id, answers)` 回复。每个答案以问题的内层 `id` 为键。使用 `message` 和稳定的 `request_id` 可补充要求。用户取消时传 `cancel=true`。相同任务或消息在连接中断后重试时，使用原请求编号和原参数。

自动重试仅处理连接中断和服务暂时故障，按 2、4 秒等指数退避，单次最多 30 秒。登录失效、额度不足、权限/配置错误、上下文耗尽、取消和提问超时不会自动重试。默认 2 次重试，配置硬上限最多 3 次；调用者可以降低预算，包括设为 0。这里限制的是桥接层的任务尝试次数，不是模型请求总数；每次尝试内部可包含多轮模型调用和客户端自身重试，整体仍受任务总时限约束。模型报告测试失败也不会被误当作网络错误无限重跑。涉及外部发布、推送等不可盲目重复的动作，应设 `max_retries=0`。恢复会话不等于事务回滚，也不提供外部动作“恰好一次”的保证。

最终报告默认节选至 2000 字符。返回 `report_offset` 表示还有内容，按需把偏移值传给 `codex_chat` 读取全文，每页 4000 字符。失败、取消和超时会同时返回错误。模型结束本轮并不保证所有检查通过。

本地诊断可使用 `scripts/doctor.py`。其他客户端如需旧版 11 个工具，可在安装目录的 WSL 终端运行 `venv/bin/python app/bridge.py serve-full`。Antigravity 的默认启动器使用精简接口。

执行端使用官方 Codex App Server 的 stdio 双向协议，包含实验性的动态提问工具接口。默认安装方式固定使用已测试的 CLI 版本，使用 `--codex-bin` 时则随所选 CLI 升级。每次创建和恢复会话都强制关闭内置多代理，并通过执行规则禁止嵌套启动其他 Codex。完整历史留在 Codex 一侧；只有所需的短消息、问题和报告进入 Gemini 上下文。

## 其他磁盘与运行工具

例如项目位于 `D:\Projects\my-app`，可以在安装时额外允许父目录：

```bash
bash install.sh --workspace-root /mnt/d/Projects
```

参数可重复使用；添加的目录必须已存在。已有安装也可以直接运行配置脚本，避免重新下载运行环境：

```bash
~/.local/share/antigravity-codex/venv/bin/python scripts/configure.py \
  --workspace-root /mnt/d/Projects
```

随后在 Antigravity 中重启 `codex-worker`。Windows 盘符路径和当前发行版的 WSL UNC 路径会转换为 Linux 路径。

执行环境禁用了登录 shell 和环境快照，并使用明确的 Linux `PATH`，防止调用到 Windows 的 Python 等程序。如需添加 nvm、项目专用 Node 或其他工具目录，修改安装目录下 `app/settings.json` 的 `execution_path`，同时修改 `codex-home/config.toml` 的 `shell_environment_policy.set.PATH`。这两个位置要保持一致。

## 配置位置与更新

以下路径均相对于安装目录：

| 路径 | 内容 |
| --- | --- |
| `bin/codex-worker` | 使用隔离环境的 Codex 命令入口 |
| `bin/start-mcp.sh` | 供 Antigravity 自动启动的 MCP 入口 |
| `app/settings.json` | 工作目录范围、运行路径等本机配置 |
| `codex-home/config.toml` | 独立 Codex 配置，可指定模型 |
| `codex-home/AGENTS.md` | Codex 的执行职责 |
| `state/` | 本机任务记录与日志 |
| `backups/`、`installation.json` | 配置修改前的备份、目标路径和文件摘要 |

Antigravity 全局配置目录为 `~/.gemini/config`；Windows 侧在对应 Windows 用户目录下。安装器只合并 `mcp_config.json` 中的 `codex-worker` 项，并安装 `skills/codex-delegate/SKILL.md` 和 `rules/codex-delegation.md`。

更新代码后可重新安装：

```bash
git pull --ff-only
bash install.sh
```

先结束正在执行的任务，并关闭 Antigravity 中的这个 MCP 服务，再更新。脚本会拒绝覆盖存在活动任务的环境。重复安装保留已有工作区列表、执行路径、登录文件与自定义 Codex 配置；分工规则和服务程序会随仓库更新。v2 在已有任务数据库上增加字段，保留旧任务和会话；升级后需要重启 Antigravity 的 MCP 服务，重新发现两个对话工具。安装过程中发生配置写入错误，会恢复已改动的配置文件；下载的运行环境不属于该回滚范围。

发现已有不同的 `codex-worker` 项时，默认停止。检查后确实要替换，可加 `--replace-existing`；原内容会进入备份。停用时，在 Antigravity 禁用 `codex-worker`，并移除或停用 `codex-delegation` 规则即可，无需退出日常 Codex。

## 版本与验证

初始固定版本：Codex CLI `0.169.0`、Python `3.12.14`、uv `0.12.5`、MCP Python SDK `2.3.0`。Python 依赖固定在 `requirements.lock.txt`。它们是本项目验证所用的版本，并非声称一直是最新版本。

运行服务与安装配置测试无需登录真实账号。

```bash
~/.local/share/antigravity-codex/venv/bin/python -m unittest discover -s tests -v
```

开发时在 WSL Debian 验证了真实 Codex 读取文件、修改示例项目、继续同一会话和运行项目测试；Windows → WSL 的 MCP 启动入口与 Antigravity 的健康检查也已验证。Ubuntu、不同 Windows 用户名、其他机器上的系统策略仍需在目标环境验证，不能把本机测试当作所有平台保证。

v1 安装器曾在全新目录中完成独立下载安装与 Windows → WSL 启动验证。v2 验证了数据库兼容、旧任务续接、实时提问/答复、运行中补充指令、断线重连、崩溃恢复、重试上限、取消与上下文预算；安装器会复制新增模块并保留账号凭据。测试只在 Debian 实机上完成，其他发行版需自行验证。

## 官方参考

- [Antigravity MCP 配置](https://antigravity.google/docs/mcp)
- [Antigravity Skills](https://antigravity.google/docs/skills)
- [Antigravity Rules](https://antigravity.google/docs/rules)
- [Codex App Server 双向协议](https://learn.chatgpt.com/docs/app-server)
- [uv 安装器环境变量](https://docs.astral.sh/uv/reference/environment/#uv_unmanaged_install)

本项目使用官方 Codex CLI 的 App Server 接口和官方 MCP Python SDK，自行提供 MCP 转接服务。
