import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from langchain_tavily import TavilySearch
from mcp.server.fastmcp import FastMCP

from app.config.setting import settings
from app.core.exceptions import ToolExecutionError
from app.core.tool_executor import execute_with_retry

# web_search具体实现
load_dotenv(override=True)

# 声明服务器
mcp = FastMCP(
    "Research Search Server"
)

# 声明工具
tavily_search = TavilySearch(max_results=settings.TAVILY_MAX_RESULTS)


#获取evidence_id这个属性
def build_evidence_id(url: str) ->str:
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return "ev_" + digest[:16]


# 从raw_result中提取evidences
def build_evidences(raw_results: list):
    evidences = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        title = item.get("title", "")
        content = item.get("content", "")
        url = item.get("url", "")
        if not url or not content:
            continue
        score = item.get("score", 0.0)

        try:
            score = float(score)
        except (TypeError, ValueError):
            score = 0.0
        evidence = {
                "id" : build_evidence_id(url),
                "title" : title,
                "content" : content,
                "source" : "tavily",
                "url" : url,
                "created_at" : datetime.now(timezone.utc).isoformat(),
                "retrieval_score" : score,
            }
        evidences.append(evidence)
    return evidences


# 使用服务器注册工具，让工具变为mcp_tools
@mcp.tool()
async def web_search(query: str) -> str:
    """
    Search the web using Tavily

    Args:
        query: Search query

    Returns:
        search results as formatted string

    """
    if not query.strip():
        raise ToolExecutionError(
            "Search query cannot be empty",
            tool_name = "web_search",
            retryable=False,
        )
    try:
        print(f"[mcp] web_search called, query: {query}")
        # results = await tavily_search.ainvoke({"query": query})
        # 返回真实搜索结果，而非仅仅是 query
        result = await execute_with_retry(
            lambda: tavily_search.ainvoke(query),
            tool_name="tavily_search",
            timeout=settings.tool_timeout,
            max_retries=settings.tool_max_retries,
        )
        raw_results = result.get("results", []) if isinstance(result, dict) else []
        evidences = build_evidences(raw_results)
        payload = {
            "query": query,
            "evidences": evidences,
        }

        return json.dumps(payload, ensure_ascii=False)
        # print(f"[mcp] web_search done, results count={len(results) if results else 0}", file=sys.stderr)
        # return str(results)
    except Exception as e:
        print(f"[mcp] web_search error: {e}", file=sys.stderr)
        return f"search failed: {e}"
if __name__ == "__main__":

    print(
        "MCP Server starting...",
        file=sys.stderr
    )

    mcp.run(
        transport="stdio"
    )
