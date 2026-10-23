from langsmith import uuid7

from app.schemas.common import ResearchQuery
from app.config.model import llm
from app.config.model import MODEL_NAME
from app.observabilty.trace import trace_llm_sync, complete_llm_trace


def planner(user_query: str, memories_context) -> dict:
    prompt = f"""
    你是一名科研规划 Agent。
    
    用户研究问题：
    
    {user_query},
    过去的研究记忆：

    {memories_context}

    
    请制定一个清晰、可执行的科研研究计划。
    
    要求：
    
    1. 明确研究目标
    2. 拆分关键研究方向
    3. 明确需要搜索的信息
    4. 明确最终报告需要回答的问题
    5. 判断哪些问题过去已经研究过
    6. 不要重复研究已经有充分证据支持的问题
    7. 找出过去研究没有覆盖的内容
    8. 将缺失内容分配给 Researcher
    9. 最终的相似度的参考指标为score字段
    
    只输出结构化研究计划。
    """

    structured_llm = llm.with_structured_output(
        ResearchQuery,
        include_raw=True,
    )

    run_id = str(uuid7())
    with trace_llm_sync(node_name="planner", model_name=MODEL_NAME) as trace:
        response = structured_llm.invoke(prompt, config={
            "metadata": {
                "agent": "planner",
            },
            "run_id" : run_id,
        })

        complete_llm_trace(trace, response)
    parsed_result = response["parsed"]
    return {
        "research_brief" : parsed_result.research_brief,
        "research_gaps" : parsed_result.research_gaps,
    }
