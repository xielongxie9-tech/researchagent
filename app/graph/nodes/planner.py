import logging

from app.agents.planner import planner
from app.graph.state import ResearchState
from app.memory.retriever import ResearchMemoryRetriever
from app.observabilty.trace import traced_node
from app.config.setting import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


# 使用装饰器将节点的耗时动态的添加入state中
@traced_node("planner")
def planner_node(state: ResearchState) -> ResearchState:
    """
    计划节点，通过获取用户的问题然后制定研究的计划。
    接收一个完整的state，然后返回在逻辑中更新的state
    """
    # 判断state中的query是否存在
    user_query = state.get("query", "")
    if not user_query:
        return state
     # 在milvus中进行相似度的检索
    try:
        retriever = ResearchMemoryRetriever()
        memories = retriever.retrieve(user_query)
    except Exception as exc:
        # 长期记忆是增强能力；Milvus 暂时不可用时应继续完成核心研究。
        logger.warning("research memory unavailable: %s", exc)
        memories = []
    memories_context = "\n\n".join(f"""
    Topic : memory.get("topic"),
    Claim : memory.get("claim"),
    Evidence : memory.get("evidence"),
    Source_title : memory.get("source_title"),
    Source_url : memory.get("source_url"),
    Source_type : memory.get("source_type"),
    Confidence : memory.get("confidence"),
    Similarity : memory.get("similarity"),
    Score : memory.get("score"),
    """
    for memory in memories)
        # 调用底层的agent进行plan
    planner_agent_result = planner(user_query, memories_context)
    research_brief = planner_agent_result["research_brief"]
    research_gaps = planner_agent_result["research_gaps"]
    return {
            "research_brief": research_brief,
            "research_gaps": research_gaps,
            "status": "PLANNER",
    }

