from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from assistente.config import Settings


def _write_mcp_log(settings: Settings, payload: dict[str, Any]) -> None:
    settings.mcp_logs_dir.mkdir(parents=True, exist_ok=True)
    day_file = settings.mcp_logs_dir / f"mcp-calls-{datetime.now(timezone.utc).date()}.jsonl"
    with day_file.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(payload, ensure_ascii=False) + "\n")


async def _run_mcp_tool_async(question: str, context: str, settings: Settings) -> dict[str, Any]:
    from langchain_mcp_adapters.client import MultiServerMCPClient

    if not settings.mcp_server_script.exists():
        return {"ok": False, "reason": "mcp_server_not_found"}

    client = MultiServerMCPClient(
        {
            "checklist": {
                "command": "python",
                "args": [str(settings.mcp_server_script)],
                "transport": "stdio",
            }
        }
    )
    tools = await client.get_tools()
    allowed = set(settings.mcp_tool_allowlist)
    selected = [tool for tool in tools if tool.name in allowed]
    if not selected:
        return {"ok": False, "reason": "tool_not_in_allowlist"}

    tool = selected[0]
    args = {"task": question, "context_excerpt": context[:6000]}
    result = tool.invoke(args)
    return {
        "ok": True,
        "tool_name": tool.name,
        "result": result,
    }


def run_mcp_checklist(question: str, context: str, settings: Settings) -> dict[str, Any]:
    if not settings.mcp_enabled:
        return {"ok": False, "reason": "mcp_disabled"}

    try:
        result = asyncio.run(_run_mcp_tool_async(question, context, settings))
        _write_mcp_log(
            settings,
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "question": question,
                "allowed_tools": list(settings.mcp_tool_allowlist),
                "result": result,
            },
        )
        return result
    except Exception as exc:  # pragma: no cover
        safe = {"ok": False, "reason": "mcp_error", "detail": str(exc)}
        _write_mcp_log(
            settings,
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "question": question,
                "allowed_tools": list(settings.mcp_tool_allowlist),
                "result": safe,
            },
        )
        return safe

