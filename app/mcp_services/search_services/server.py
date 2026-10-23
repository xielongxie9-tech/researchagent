import json
import os
import sys

from dotenv import load_dotenv
from fastmcp import FastMCP

from app.rag.hybrid_retriever import HybridRetriever

load_dotenv()

if not os.getenv("TAVILY_API_KEY"):
    raise RuntimeError("TAVILY_API_KEY is not configured")

mcp = FastMCP("research search server")

hybrid_retriever = HybridRetriever()

@mcp.tool
async def web_search(query: str) ->str:
    """
        使用 Hybrid Retrieval 搜索。

        Retrieval 来源：

        1. 本地 VectorStore
        2. Tavily Web Search

        最后通过 Weighted RRF
        进行候选融合。
    """
    print(
        f"SERVER: hybrid web_search called: "
        f"{query}",
        file=sys.stderr,
    )
    retrieval_result = await hybrid_retriever.retrieve(query)
    evidences = retrieval_result.get("results", [])
    payload = {
        "query" : query,
        "retrieval_type" : "hybrid",
        "results" : evidences,
        "vector_count" : retrieval_result.get("vector_count", 0),
        "web_count" : retrieval_result.get("web_count", 0),
        "fused_count" : retrieval_result.get("fused_count", 0),
        "reranked_count" : retrieval_result.get("reranked_count", 0),
    }
    print(
        "SERVER: hybrid retrieval completed: "
        f"{len(evidences)} results",
        file=sys.stderr,
    )
    return json.dumps(payload, ensure_ascii=False)

if __name__ == "__main__":
    print(
        "MCP Hybrid Search Server starting...",
        file=sys.stderr,
    )
    mcp.run(transport="stdio")
