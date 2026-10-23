import hashlib

from app.graph.state import ResearchState
from app.agents.research_agent import researcher_agent
from app.config.setting import settings
from evaluation.datasets.models import Evidence
from app.graph.error_handler import build_error_state
from app.rag.query_freiniter import refine_query
from app.tools.search_tool import search_candidates


async def research_node(state: ResearchState) -> ResearchState:
    """
    research工厂，创建research_agent对于task进行检索
    """
    try:
        original_query = state["query"]
        curren_query = original_query
        searched_queries = state.get("searched_queries", [])
        exists_evidences = state.get("evidences", [])
        retrieval_round = state.get("retrieval_round", 0)
        best_score = 0.0
        retrieval_stop_reson = ""
        max_rounds = min(state.get("max_retrieval_rounds",settings.RETRIEVAL_MAX_ROUNDS), settings.RETRIEVAL_MAX_ROUNDS)
        while retrieval_round < max_rounds:
            retrieval_round += 1
            print(f"\n======================== Retrieval Round {retrieval_round} ======================")
            print(f"Query : {curren_query}")
            # 粗粒度的去重，如果要使用细粒度的去重可以使用向量化之后使用余弦相似度进行然后设置阈值进行计算或者直接使用大模型进行判断
            if curren_query.strip().lower() in [query.strip().lower() for query in searched_queries]:
                break
            searched_queries.append(curren_query)
            candidates = search_candidates(curren_query, top_k=settings.RETRIEVAL_TOP_K)
            if not candidates:
                retrieval_stop_reson = "sufficient evidence"
                break
            # 对于给出的candidates进行去重
            exists_ids = [evidence.id for evidence in exists_evidences]
            new_candidates = []
            for candidate in candidates:
                evidence_id = candidate["id"]
                if evidence_id in exists_ids:
                    continue
                evidence = Evidence(
                    id = evidence_id,
                    title = candidate["title"],
                    content = candidate["content"],
                    source = candidate["source"],
                    url = candidate["url"],
                    created_at=candidate["created_at"],
                    retrieval_score = candidate["retrieval_score"],
                )
                new_candidates.append(evidence)
                exists_ids.append(evidence.id)
            exists_evidences.extend(new_candidates)
            best_score = max(
                    (evidence.retrieval_score
                    for evidence in exists_evidences),
                    default=0.0
            )
            if best_score >= settings.RETRIEVAL_MIN_SCORE and new_candidates:
                retrieval_stop_reson = "sufficient retrieval evidence"
                break
            refined_query = refine_query(
                original_query=original_query,
                current_query=curren_query,
                review_result=state.get("review_result", ""),
                searched_queries=searched_queries,
            )
            if not refined_query:
                print("===========问题研究完毕===========")
                retrieval_stop_reson = "not refined query"
                break
            curren_query = refined_query
        exists_evidences.sort(key=lambda evidence: evidence.retrieval_score, reverse=True)

        review_result = state.get("review_result", "")
        messages = state.get("research_messages", [])
        task = state.get("curr_task", "")
        research_result = await researcher_agent(review_result=review_result, messages=messages, task=task,
                                                 max_tool_calls=settings.max_tool_calls, evidences=exists_evidences)
        # 返回调用的结果
        return {
            "research_messages": research_result.get("research_messages", []),
            "research_results": research_result.get("research_results", []),
            "status": "SEARCHER",
            "research_rounds": state.get("research_rounds", 0),
            "evidences" : research_result.get("evidences", []),
            "searched_queries" : searched_queries,
            "retrieval_round" : retrieval_round,
            "retrieval_stop_reson" : retrieval_stop_reson,
            "citations" : research_result.get("citations", []),
            "retrieval_metrics" : research_result.get("retrieval_metrics", []),
        }
    except Exception as e:
        return build_error_state(
            failed_node = "researcher",
            error = str(e),
            failed_tool= "tavily_search",
        )

# def normalize_query(query) -> str:
#     """将query进行归一化处理
#     """
#     query = query.strip().lower()
#     return hashlib.sha256(query.encode("utf-8")).hexdigest()
