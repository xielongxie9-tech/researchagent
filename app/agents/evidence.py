from app.schemas.common import ResearchEvidenceList
from app.config.model import llm, MODEL_NAME
from app.observabilty.trace import trace_llm_sync, complete_llm_trace


def extra_evidence(
        task: str,
        research_text: str
):
    prompt = f"""
    你是一名科研提取Agent。

    当前的研究任务是 {task}，

    Researcher搜集到的资料: {research_text}

    请从资料中提取可靠的科研直接。

    要求：
    1. 每条Evidence必须对应一个明确的研究结论
    2. 必须保存原始来源标题
    3. 必须保留原始来源的URL
    4. 不允许凭空捏造来源
    5. 不确定的信息降低confidence
    6. 不相关的消息不要提取
    7. 尽量避免重复的Evidence

    请结构化输出Evidencedatasets
    """
    structured_llm = llm.with_structured_output(
        ResearchEvidenceList,
        include_raw=True,
    )
    with trace_llm_sync(node_name="evidence",model_name=MODEL_NAME) as trace:
        response = structured_llm.invoke(prompt)
        complete_llm_trace(trace, response)
    parsed_result = response["parsed"]
    return parsed_result
