import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.config.setting import get_settings
from evaluation.datasets.models import Evidence

settings = get_settings()


class MCPExecutor():
    def __init__(self, tools_map: dict):
        self.tools_map = tools_map

    #     执行一次tool
    async def execute(self, tool_call) -> dict[str, Any]:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        tool = self.tools_map.get(tool_name)
        if tool is None:
            return {
                "result": (
                    f"Tool '{tool_name}' not found. "
                    f"Available: {list(self.tools_map.keys())}"
                ),
                "evidence": [],
            }

        try:
            result = await asyncio.wait_for(
                tool.ainvoke(tool_args),
                timeout=settings.tool_timeout,
            )
            content = _normalize_tool_content(result)
            return {
                "result": content,
                "evidence": parse_evidences(content),
            }
        except asyncio.TimeoutError:
            return {
                "result": "Timed out Error",
                "evidence": [],
            }
        except Exception as e:
            return {
                "result": (
                    f"Tool Execute Failed:\nTool Name: {tool_name}\n"
                    f"Error: {e}"
                ),
                "evidence": [],
            }


def _normalize_tool_content(result: Any) -> str:
    """把 MCP 工具的不同返回类型统一成可写入 ToolMessage 的字符串。"""
    if isinstance(result, str):
        return result

    content = getattr(result, "content", None)
    if content is None and isinstance(result, dict):
        content = result.get("content")
    if isinstance(content, (list, tuple)):
        text_parts = _extract_text_parts(content)
        if text_parts:
            return "\n".join(text_parts)
    if isinstance(content, str):
        return content
    if isinstance(content, (dict, list)):
        return json.dumps(content, ensure_ascii=False, default=str)

    if isinstance(result, (list, tuple)):
        text_parts = _extract_text_parts(result)
        if text_parts:
            return "\n".join(text_parts)
    if isinstance(result, (dict, list)):
        return json.dumps(result, ensure_ascii=False, default=str)

    return str(result)


def _extract_text_parts(items: list | tuple) -> list[str]:
    parts = []
    for item in items:
        if isinstance(item, str):
            parts.append(item)
            continue
        if isinstance(item, dict):
            text = item.get("text")
        else:
            text = getattr(item, "text", None)
        if isinstance(text, str):
            parts.append(text)
    return parts


def parse_evidences(tool_result: str | dict | list) -> list[Evidence]:
    """解析 MCP search 返回的 Evidence 列表。"""
    payload = tool_result
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            return []

    if isinstance(payload, list):
        candidates = payload
    elif isinstance(payload, dict):
        candidates = payload.get("results") or payload.get("evidences") or []
    else:
        return []

    evidences = []
    for item in candidates:
        if not isinstance(item, dict):
            continue
        try:
            created_at = item.get("created_at")
            if isinstance(created_at, str):
                parsed_created_at = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                )
            elif isinstance(created_at, datetime):
                parsed_created_at = created_at
            else:
                parsed_created_at = datetime.now(timezone.utc)

            evidences.append(Evidence(
                id=item.get("id") or str(uuid.uuid4()),
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=item.get("content", ""),
                source=item.get("source", "unknown"),
                created_at=parsed_created_at,
                retrieval_score=float(item.get("retrieval_score", 0.0) or 0.0),
                rerank_score=float(item.get("rerank_score", 0.0) or 0.0),
                retrieval_source=item.get("retrieval_source", "unknown"),
            ))
        except (TypeError, ValueError, KeyError):
            continue
    return evidences


def parse_evidence(tool_result: dict) -> Evidence:
    evidence_id = str(uuid.uuid4())
    return Evidence(
        id=evidence_id,
        title=tool_result.get("title", ""),
        url=tool_result.get("url", ""),
        content=tool_result.get("content", ""),
        source=tool_result.get("source", "unknown"),
        created_at=datetime.now(timezone.utc),
        retrieval_score=float(tool_result.get("retrieval_score", 0.0) or 0.0),
        retrieval_source=tool_result.get("retrieval_source", "unknown"),
    )
