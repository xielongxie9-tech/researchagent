import logging

from langsmith import uuid7

from app.config.model import llm
from app.memory.writer import ResearchMemoryWriter
from app.utils.format_result import format_results
from app.config.model import MODEL_NAME
from app.config.setting import settings
from app.observabilty.trace import trace_llm_sync, complete_llm_trace

logger = logging.getLogger(__name__)


def writer(research_brief: str,
           final_results: list,
           synthesized_evidences: list,
           evidences: list) -> dict:
    results_text = format_results(final_results)
    evidence_text = format_evidences(evidences)
    if len(results_text) > settings.writer_context_max_chars:
        results_text = (results_text[:settings.writer_context_max_chars]
        + "\n\nresearch context truncated")
    prompt = f"""
    你是一名科研报告撰写专家。

    研究目标：

    {research_brief}

    可靠的研究结果为：

    {results_text}
    
    可靠的研究证据为：
    {evidence_text}

    请基于上述真实的研究Evidence撰写最终的科研研究报告。

    要求：

    1. 使用 Markdown。
    2. 包含摘要。
    3. 包含研究背景。
    4. 包含核心研究内容。
    5. 包含技术分析。
    6. 包含研究结论。
    7. 包含未来研究方向。
    8. 只能使用提供的研究资料和 Evidence。
    9. 重要事实必须使用 [数字] 引用。
    10. [数字] 必须对应 Evidence 编号。
    11. 不允许虚构 Evidence。
    12. 优先使用 retrieval_score 较高的 Evidence。
    13. Evidence 无法支撑的内容不要写成确定事实。
    """

    run_id = str(uuid7())
    with trace_llm_sync(node_name="writer", model_name=MODEL_NAME) as trace:
        response = llm.invoke(
            prompt,
            config={
                "metadata": {
                    "agent": "writer",
                },
                "run_id": run_id,
            }
        )
        complete_llm_trace(trace, response)
    try:
        research_memory_writer = ResearchMemoryWriter()
        research_memory_writer.save(synthesized_evidences)
    except Exception as exc:
        # 长期记忆是增强能力，不应阻止最终报告返回。
        logger.warning("research memory write skipped: %s", exc)
    return {
        "final_report" : response.content,
    }



def format_evidences(evidences: list):
    results = []
    for index, evidence in enumerate(evidences, start=1):
        results.append(
            f"""
            [{index}]
            EvidenceId: {evidence.id}
            Title: {evidence.title}
            Source: {evidence.source}
            Content: {evidence.content}
            Url: {evidence.url} 
            retrieval_score: {evidence.retrieval_score:4f}
            rerank_score: {evidence.rerank_score:4f}
            retrieval_source: {evidence.retrieval_source}
            """
        )
    return "\n".join(results)
