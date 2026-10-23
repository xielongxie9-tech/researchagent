
from langsmith import uuid7

from app.schemas.common import ResearchReviewer
from app.config.model import llm, MODEL_NAME
from app.observabilty.trace import trace_llm_sync, complete_llm_trace
from app.utils.format_result import format_results


def reviewer(research_results :list,
             research_brief: str,
             synthesized_evidences :list,
             synthesized_conflicts :list,
             ):
    research_text = format_results(research_results)
    evidence_text = "\n\n".join(
        f"""
        Claim: {item.claim},
        Evidence: {item.support_evidence},
        Sources: {",".join(item.source_title)},
        Confidence: {item.confidence},
        Conflict: {item.is_conflicted}
        """
        for item in synthesized_evidences
    )
    conflicts_text = "\n\n".join(
        f"""
        Topic: {conflict.topic},
        Claims: {",".join(conflict.claims)},
        Explanation: {conflict.explanation},
        Resolution: {conflict.resolution}
    """
        for conflict in synthesized_conflicts
    )

    prompt = f"""
        你是一名严格的科研 Reviewer。
        
        研究目标：
        {research_brief}
        研究结果： 
        {research_text}
        当前研究证据： 
        {evidence_text}   
        当前研究包含的冲突：
        {conflicts_text}
        
        请检查：
        
        1. Evidence 是否覆盖研究目标
        2. Evidence 是否具有足够来源支持
        3. 是否存在 unresolved conflict
        4. 是否存在低 confidence 的核心结论
        5. 是否存在只有单一低质量来源支持的重要结论
        6. 是否存在 Researcher 之间的信息冲突
        7. 如果存在关键冲突且没有合理解释，则要求继续研究
        
        如果研究结果已经足够：
        
        设置passed = true
        
        否则：
        
        设置passed = false
        
        并说明下一轮应该补充什么。
        """

    review_llm = llm.with_structured_output(
        ResearchReviewer,
        include_raw=True,
    )

    run_id = str(uuid7())
    with trace_llm_sync(node_name="reviewer", model_name=MODEL_NAME) as trace:
        response = review_llm.invoke(prompt, config={
            "metadata": {
                "agent": "reviewer",
            },
            "run_id": run_id,
        })
        complete_llm_trace(trace, response)
    parsed_result = response["parsed"]
    return {
        "review_result": parsed_result.review_result,
        "review_passed": parsed_result.passed
    }
