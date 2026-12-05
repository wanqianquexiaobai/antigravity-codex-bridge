#!/usr/bin/env python3
"""Check the real MCP transport without submitting a paid model task."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters


async def check(base):
    params = StdioServerParameters(command=str(base / "bin/start-mcp.sh"), args=[])
    async with Client(params) as client:
        listing = await client.list_tools()
        names = {tool.name for tool in listing.tools}
        if names != {"codex_submit", "codex_chat"}:
            raise RuntimeError("Unexpected Antigravity tools: " + str(sorted(names)))
    process = await asyncio.create_subprocess_exec(
        str(base / "venv/bin/python"), str(base / "app/bridge.py"), "health",
        stdout=asyncio.subprocess.PIPE)
    output, _ = await process.communicate()
    if process.returncode:
        raise RuntimeError("Local Codex health check failed.")
    health = json.loads(output)
    print(json.dumps({"mcp_connected": True, "tools": sorted(names), **health},
                     ensure_ascii=False, indent=2))
    return 0 if health["authenticated"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-dir", default=str(Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "antigravity-codex"))
    args = parser.parse_args()
    sys.exit(asyncio.run(asyncio.wait_for(check(Path(args.install_dir).expanduser().resolve()), 60)))
