---
name: codex-delegate
description: 通过 codex-worker MCP 委派软件实现、修复、测试与审查；查询模型和额度，处理执行中的提问与补充指令，按增量进度和有限报告预算完成验收。
---

# Gemini 指挥，Codex 实现

用户要求快速模式时，选择 `codex_models` 中 `supports_fast_mode=true` 的指定模型，并传 `fast_mode=true`。指定模型不支持时告知用户。要求标准速度时传 `false`。新任务省略时使用 Codex 默认设置，续接省略时沿用上次选择。思考强度单独设置。快速模式可能增加额度消耗。

Gemini 负责创意、设计、拆任务和验收；Codex 负责实现与验证。遵循用户对工作方式的明确要求。普通问答、纯创意讨论不必委派。

1. 首次使用调用 `codex_health`，确认 `bridge_version` 为 2.x、登录有效。需要选择模型时调用 `codex_models`；需要额度细节时调用 `codex_quota`。数据缓存 60 秒，必要时传 `refresh=true`。额度是服务提供的时间窗口百分比和恢复时间，不是剩余 token 数；缺失值视为未知。`default_model` 是默认配置/目录值，任务开始后的 `actual_model` 才是本轮实际模型。
2. 在 `codex_submit.task` 写明目标、设计、文件范围、约束和验收检查。聊天记录和图片不自动传递；补充必要描述及可访问文件路径。使用具体项目的绝对目录。分析用 `read-only`；已授权的实现用 `workspace-write`。
   用户指定思考强度时，从 `codex_models` 核对所选模型的 `supported_reasoning_efforts`，把对应值放进 `codex_submit.reasoning_effort`。如果该模型不支持用户指定的值，说明可选档位。省略该参数会使用 Codex 的配置和模型默认值。续接任务默认继承上次选择，用户指定新档位时传 `codex_continue.reasoning_effort`。
3. 每个任务使用唯一 `request_id`，提交重试时复用原 ID 和完全相同的参数。保存 `job_id`，不要把提交成功当成任务完成。同一服务只允许一个活动任务，包括等待回答和退避重试。
4. 默认最多重试 2 次，始终受原始总时限约束。连接/服务暂时失败可自动重试；登录失效、额度不足、配置/权限错误、问题等待超时及取消不自动重试。发布、推送、外部写入等不可盲目重复的任务应指定 `max_retries=0`，并遵循用户对该动作的授权。重试会恢复同一会话并检查已产生的修改，不保证外部动作恰好执行一次。
5. 调用 `codex_status(job_id, wait_seconds=20, after_cursor=上次cursor)` 获取增量进度。首次可不传游标。返回 `more_events=true` 时用新游标、`wait_seconds=0` 取完余下事件。`unchanged=true` 时不重复转述进度，也不要读取原始日志来填充上下文。
6. 状态为 `waiting_input` 时读取 `questions`。普通实现/设计问题由 Gemini 在用户已授权范围内作决定，再调用 `codex_reply(job_id, question_id, answers)`。外层 `question_id` 标识这次提问；`answers` 以每个内层问题的 `id` 为键、回答文本为值。账号、凭据、权限扩大或必须由用户决定的事项交给用户；不要猜测答案或通过回复绕过授权。问题默认等待最多 10 分钟，并受任务总时限约束。回答提交不等于送达；刚回答后 questions 暂时为空时，等待送达，不要重复作答。继续查询 `answer_delivered` 与任务状态。
7. 需要在运行途中补充要求时，使用 `codex_send(job_id, message, request_id)`；等待送达事件。仅 `running` 且已有 `turn_id` 时可发送；等待提问应使用 `codex_reply`。重试同一补充消息必须使用相同 ID，防止重复指令。连接丢失时送达状态可能不确定，先查看结果再决定下一步。
8. 状态为 `retry_wait` 时让服务按预算恢复，不另建重复任务。服务进程中断后，用 `codex_list_jobs` 找回任务；下一次查询可在预算和时限内重启失去的工作进程。电脑/WSL 关闭期间无法执行，也不会自动唤醒 Gemini。
9. 进入终态后先调用 `codex_result`，默认读取最多 2000 字符的报告节选。如果 `truncated=true`，按验收需要使用 `view="full"` 和 `next_offset` 分页读取完整检查证据（默认每页 4000，最多 8000 字符）。节选不是语义摘要；不能因省略部分而假设检查通过。`succeeded` 只表示模型完成本轮。
10. 需要进一步修改时，对已结束任务调用 `codex_continue`，传入具体反馈及新 `request_id`。它继续原会话，但返回新的 `job_id`。不要用“最近一次会话”。旧版保存的任务记录仍可查询和续接。
11. 用户取消时调用 `codex_cancel`，查询到终态。取消、失败和超时保留部分修改，恢复前先检查现场。

Codex 的内置多代理工具在每次启动时强制关闭；不要要求它递归启动其他 Codex。Codex 工作时，Gemini 不同时修改同一批文件。只接收必要进度、决策问题和报告，完整内部对话、推理和命令输出不自动回传。不要把该流程的安装视作发布、部署、推送或对外发送信息的额外授权。
