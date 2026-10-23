import asyncio
import hashlib
import os
from datetime import datetime

from langchain_tavily import TavilySearch

from app.config.setting import get_settings
from app.rag.reranker import Reranker
from app.tools.search_tool import search_candidates

settings = get_settings()

class HybridRetriever:
    def __init__(self):
        self.tavily = None
        if os.getenv("TAVILY_API_KEY"):
            self.tavily = TavilySearch(max_results=settings.HYBRID_WEB_TOP_K)
        self.reranker = None
        if settings.RERANK_ENABLE:
            self.reranker = Reranker()
        self.rerank_lock = asyncio.Lock()

    @staticmethod
    def build_web_evidence_id(url: str) -> str:
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return "ev_" + digest[:16]

    @staticmethod
    def build_dedup_key(candidate: dict) ->str:
        """
        WebEvidence 使用url进行去重

        LocalEvidence使用id进行去重

        如果url是正常的http/https
        则优先使用url
        """
        url = (candidate.get("url", "") or "")

        if (url.startswith("http://") or url.startswith("https://")):
            return  "url:" + url.rstrip("/")

        candidate_id = candidate.get("id", "")
        if candidate_id:
            return "id:" + candidate_id

        content = candidate.get("content", "")
        digest = hashlib.sha1((candidate.get("title", "") + content).encode("utf-8")).hexdigest()
        return "content:" + digest

    def retrieve_web(self, query: str) -> list[dict]:
        """
        Tavily Web Research
        """
        result = self.tavily.invoke({"query": query})

        raw_results = []
        if isinstance(result, dict):
            raw_results = result.get("results", [])
        elif isinstance(result, list):
            raw_results = result
        else:
            raw_results = []

        candidates = []

        for item in raw_results:
            if not isinstance(item, dict):
                continue

            title = item.get("title", "") or ""
            content = item.get("content", "") or ""
            url = item.get("url", "") or ""
            if not content or not url:
                continue

            candidates.append({
                "id" : self.build_web_evidence_id(url),
                "title" : title,
                "content" : content,
                "source" : "tavily",
                "url" : url,
                "created_at" : datetime.now(),
                "retrieval_score" : float(item.get("score", 0.0) or 0.0),
                "retrieval_source" : "tavily",
            })
        return candidates

    @staticmethod
    def fuse_candidates(vector_candidates: list[dict],
                        web_candidates: list[dict], rrf_k: int,
                        vector_weight: float, web_weight: float,
                        final_top_k,) -> list[dict]:
        """
        Weighted Reciprocal Rank Fusion

        注意：
        Vector和Tavily的score不能简单的直接
        相加，因为二者的含义不一样。

        最终使用：
        weight / (rrf_k + rank)计算最终的分数的值，分数越高越好
        """

        merged = {}
        def add_source(candidates, source_weight):
            for rank, candidate in enumerate(candidates):
                key = HybridRetriever.build_dedup_key(candidate)
                fusion_score = source_weight / (rrf_k + rank)
                if key not in merged:
                    merged[key] = {
                        "candidate" : dict(candidate),
                        "fusion_score" : fusion_score,
                        "sources" : [candidate.get("retrieval_source", "")],
                    }
                else:
                    merged[key]["fusion_score"] += fusion_score
                    current_source = merged[key]["sources"]
                    new_source = candidate.get("retrieval_source", "")
                    if new_source and new_source not in current_source:
                        current_source.append(new_source)
                        current_candidate = merged[key]["candidate"]
                        if len(candidate["content"]) > current_candidate["content"]:
                            current_candidate["content"] = candidate["content"]
                            current_candidate["title"] = candidate["title"]
                            current_candidate["url"] = candidate["url"]
        add_source(vector_candidates, vector_weight)
        add_source(web_candidates, web_weight)
        ranked = sorted(merged.values(), key=lambda item: item["fusion_score"], reverse=True)
        if not ranked:
            return []
        max_score = ranked[0]["fusion_score"]

        results = []

        for item in ranked[:final_top_k]:
            candidate = item["candidate"]
            candidate["retrieval_score"] = item["fusion_score"] / max_score if max_score > 0 else 0.0
            candidate["source"] = "+".join(set(item["sources"]))
            candidate["retrieval_source"] = "hybrid"
            results.append(candidate)
        return results

    async def retrieve(self, query: str) -> dict:
        """
        同时执行vector + tavily
        最后进行hybrid fusion
        """
        vector_task = self.retrieve_vector_async(query)
        web_task = self.retrieve_web_async(query)
        vector_candidates, web_candidates = await asyncio.gather(vector_task, web_task)
        if settings.RETRIEVAL_MODE == "vector":
            web_candidates = []
        elif settings.RETRIEVAL_MODE == "web":
            vector_candidates = []
        elif settings.RETRIEVAL_MODE in {"hybrid", "hybrid_rerank"}:
            pass
        else:
            raise ValueError(
                "RETRIEVAL_MODE must be one of 'vector', 'web', "
                f"'hybrid' or 'hybrid_rerank', got {settings.RETRIEVAL_MODE}"
            )
        fuse_candidates = self.fuse_candidates(
            vector_candidates=vector_candidates,
            web_candidates=web_candidates,
            rrf_k=settings.HYBRID_RRF_K,
            vector_weight=settings.HYBRID_VECTOR_WEIGHT,
            web_weight=settings.HYBRID_WEB_WEIGHT,
            final_top_k=settings.HYBRID_FINAL_TOP_K,
        )
        final_candidates = []
        if settings.RETRIEVAL_MODE == "hybrid_rerank":
            try:
                final_candidates = await self.rerank_async(query, fuse_candidates)
            except Exception as e:
                final_candidates = fuse_candidates[:settings.RERANK_FINAL_TOP_K]
                for candidate in final_candidates:
                    candidate["rerank_score"] = None
        else:
            final_candidates = fuse_candidates
        for candidate in final_candidates:
            candidate["retrieval_source"] = settings.RETRIEVAL_MODE
        return {"results" : final_candidates,
                "web_count" : len(web_candidates),
                "vector_count" : len(vector_candidates),
                "fused_count" : len(fuse_candidates),
                "reranked_count" : len(final_candidates),
                "retrieval_mode" : settings.RETRIEVAL_MODE,}


    async def retrieve_web_async(self, query: str) ->list[dict]:
        if self.tavily is None:
            return []
        try:
            result = await asyncio.to_thread(self.tavily.invoke({
                "query" : query,
            },))
            raw_results = []
            if isinstance(result, dict):
                raw_results = result.get("results", [])
            elif isinstance(result, list):
                raw_results = result
            else:
                raw_results = []

            candidates = []

            for item in raw_results:
                if not isinstance(item, dict):
                    continue

                title = item.get("title", "") or ""
                content = item.get("content", "") or ""
                url = item.get("url", "") or ""
                if not content or not url:
                    continue

                candidates.append({
                    "id": self.build_web_evidence_id(url),
                    "title": title,
                    "content": content,
                    "source": "tavily",
                    "url": url,
                    "created_at": datetime.now(),
                    "retrieval_score": float(item.get("score", 0.0) or 0.0),
                    "retrieval_source": "tavily",
                })
            return candidates
        except Exception as e:
            return []
    async def retrieve_vector_async(self, query: str) -> list[dict]:
        try:
            return await asyncio.to_thread(
                search_candidates,
                query,
                settings.HYBRID_FINAL_TOP_K,
            )
        except Exception as e:
            return []

    async def rerank_async(self, query: str, candidates: list[dict]) ->list[dict]:
        if not settings.RERANK_ENABLE or self.reranker is None or not candidates:
            return candidates[:settings.RERANK_FINAL_TOP_K]

        async with self.rerank_lock:
            return await asyncio.to_thread(
                self.reranker.rerank,
                query,
                candidates,
                settings.RERANK_FINAL_TOP_K,)

