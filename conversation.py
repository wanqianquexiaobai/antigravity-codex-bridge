"""Small Antigravity-facing MCP surface for durable Codex conversations."""
import asyncio
import json
import time
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent

from app_rpc import BRIDGE_VERSION
from job_store import TERMINAL, clip


def response(data):
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return CallToolResult(content=[TextContent(type='text', text=text)])


async def wait_for_conversation(bridge, job_id, cursor=0, wait_seconds=300):
    """Only questions and completion interrupt the wait. Sample commentary at timeout."""
    if cursor < 0:
        raise ValueError('cursor must be nonnegative.')
    deadline = time.monotonic() + wait_seconds
    next_recovery_check = 0
    while True:
        if time.monotonic() >= next_recovery_check:
            bridge.reap()
            next_recovery_check = time.monotonic() + 10
        job = bridge.get(job_id)
        data = {'job_id': job_id, 'state': job['state']}
        if job['state'] in TERMINAL:
            report = bridge.result(job_id)
            data['report'] = report['output']
            if report['truncated']:
                data['report_offset'] = 0
            if job['error']:
                data['error'] = clip(job['error'], 600)
        elif job['state'] == 'waiting_input':
            questions = bridge.questions(job_id)
            if questions:
                data['questions'] = questions
        if 'report' in data or 'questions' in data or time.monotonic() >= deadline:
            break
        await asyncio.sleep(min(1, max(0, deadline - time.monotonic())))

    # A steering failure matters even if the job subsequently finishes.
    with bridge.db() as db:
        failed = db.execute("""SELECT seq,summary FROM events WHERE job_id=? AND
            seq>? AND kind='instruction_failed' ORDER BY seq DESC LIMIT 1""", (job_id, cursor)).fetchone()
        message = db.execute("""SELECT seq,summary FROM events WHERE job_id=? AND
            seq>? AND kind='commentary' ORDER BY seq DESC LIMIT 1""", (job_id, cursor)).fetchone()
    if failed:
        data['warning'] = failed['summary']
        cursor = failed['seq']
    if message and 'report' not in data and 'questions' not in data:
        data['message'] = clip(message['summary'], 320)
        cursor = max(cursor, message['seq'])
    if cursor and 'report' not in data:
        data['cursor'] = cursor
    return response(data)


def make_conversation_server(bridge):
    server = MCPServer('codex-worker', version=BRIDGE_VERSION, log_level='WARNING',
                       instructions='Submit once. Follow active jobs with codex_chat. Stop on the final report.')

    @server.tool()
    async def codex_submit(task: str, request_id: str, working_directory: str | None = None,
                           continue_from: str | None = None,
                           mode: Literal['read-only', 'workspace-write'] | None = None,
                           model: str | None = None, reasoning_effort: str | None = None,
                           fast_mode: bool | None = None, timeout_minutes: int = 30,
                           max_retries: int | None = None) -> CallToolResult:
        """Start in a project directory or continue a finished job by ID. Reuse request_id on retry."""
        try:
            if continue_from is not None:
                if working_directory is not None or mode is not None:
                    raise ValueError('A continuation inherits its directory and mode.')
                parent = bridge.get(continue_from)
                working_directory, mode = parent['cwd'], parent['mode']
                if model is None:
                    model = parent['model']
            job = bridge.submit(task, working_directory, mode or 'read-only', request_id, model,
                                timeout_minutes, parent=continue_from, max_retries=max_retries,
                                reasoning_effort=reasoning_effort, fast_mode=fast_mode)
            return await wait_for_conversation(bridge, job['job_id'])
        except (ValueError, OSError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool()
    async def codex_chat(job_id: str, cursor: int = 0, question_id: str | None = None,
                         answers: dict[str, str] | None = None, message: str | None = None,
                         request_id: str | None = None, cancel: bool = False,
                         report_offset: int | None = None) -> CallToolResult:
        """Wait with the last cursor, answer a question, send a message with request_id, cancel, or page a report."""
        try:
            answering = question_id is not None or answers is not None
            sending = message is not None or request_id is not None
            if cursor < 0 or sum((answering, sending, cancel, report_offset is not None)) > 1:
                raise ValueError('Use one action at a time and a nonnegative cursor.')
            if report_offset is not None:
                if bridge.get(job_id)['state'] not in TERMINAL:
                    raise ValueError('The report is available after completion.')
                page = bridge.result(job_id, offset=report_offset, limit=4000, view='full')
                result = {'job_id': job_id, 'state': page['state'], 'report': page['output']}
                if page['next_offset'] is not None:
                    result['report_offset'] = page['next_offset']
                return response(result)
            if answering:
                bridge.reply(job_id, question_id, answers)
            elif sending:
                sent = bridge.steer(job_id, message, request_id)
                if sent['state'] == 'failed':
                    raise ValueError(sent['error'] or 'Instruction delivery failed.')
            elif cancel:
                bridge.cancel(job_id)
            return await wait_for_conversation(bridge, job_id, cursor)
        except (ValueError, OSError) as exc:
            raise ToolError(str(exc)) from exc

    return server
