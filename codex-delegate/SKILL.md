---
name: codex-delegate
description: 通过 codex-worker 委派任务，回答 Codex 的问题，接收简短发言和最终报告。
---

1. 用 `codex_submit` 提交目标、工作目录和验收条件。分析用默认的只读模式，用户授权修改时用 `workspace-write`。每次提交使用唯一 `request_id`。重发同一请求时复用编号和参数。外部发布等不可重复的动作需获用户授权并设 `max_retries=0`。
2. 在一次调用内等待结果。运行中用返回的 `job_id` 和 `cursor` 调用 `codex_chat` 继续等待。桥接服务每次最多等待五分钟。不要额外轮询状态、读取命令或逐条转述工具事件。
3. 收到 `questions` 后用 `codex_chat(job_id, question_id, answers)` 回答。每个答案使用对应问题的内层 ID。需要用户决定的事项交给用户。补充指令时传 `message` 和唯一 `request_id`。用户要求取消时传 `cancel=true`。
4. 收到 `report` 后向用户报告实际检查结果和错误。仅当节选缺少验收证据时，用返回的 `report_offset` 读取更多内容。需要后续修改时，用 `codex_submit` 的 `continue_from` 指定上次的任务 ID。

用户指定模型、思考强度或快速模式时，分别传 `model`、`reasoning_effort` 或 `fast_mode`。续接默认沿用原选择。Codex 执行任务期间，保留其对工作文件的独占修改。
