from langsmith import uuid7

from app.schemas.common import SynthesisResult
from app.config.model import llm
from app.utils.deduplication_url import deduplicate_based_url
from app.utils.source_priority import source_priority
from app.config.model import MODEL_NAME
from app.observabilty.trace import trace_llm_sync, complete_llm_trace


def synthesizer(evidences: list) -> dict:
    if not evidences:
        return {
            "synthesized_evidences": [],
            "synthesized_conflicts": [],
        }
    evidences = deduplicate_based_url(evidences)
    evidences.sort(key=lambda x: source_priority(x.source_type), reverse=True)
    evidences_text = []
    for index, evidence in enumerate(evidences):
        evidences_text.append(f"""
        Evidence{index}
        Claim: {evidence.claim}
        Evidence: {evidence.evidence}
        Source : {evidence.source_title}
        Url : {evidence.source_url}
        Source_type: {evidence.source_type}
        Relevance : {evidence.relevance_score}
        Confidence : {evidence.confidence}
        """)

    evidence_context = "\n\n".join(evidences_text)

    prompt = f"""
    # Role
    你是一名资深的科研证据整合专家（Evidence Synthesizer）。
    你的核心任务是对 Researcher 收集到的原始证据进行清洗、去重、冲突分析与综合评估，最终输出一份高质量、无冗余、逻辑严密的证据集合，供下游 Reviewer 进行最终审查。

    # Input Data
    当前待整合的原始证据列表：
    {evidence_context}

    # Workflow & Rules
    请严格按照以下规则处理上述证据：

    1. 去重与合并：
       - 识别并删除完全重复的证据。
       - 将描述同一事实、但表述不同的证据合并为一条，保留最准确、最详尽的描述。

    2. 冲突识别与深度分析：
       - 仔细比对不同来源的信息，识别事实层面的直接冲突。
       - 条件差异豁免：如果不同来源的结论看似不同，但受限于不同的实验环境、数据集、模型版本或评价指标，请勿将其标记为冲突。需在分析中明确指出导致结果差异的具体条件。
       - 对于真正的冲突，必须保留双方观点，并尝试基于证据质量分析可能的原因。

    3. 事实与溯源约束（红线）：
       - 绝对禁止凭空捏造、推测或引入原始证据中不存在的新事实。
       - 绝对禁止修改、伪造或替换原始来源的 URL。

    4. 置信度（Confidence）综合评估：
       - 结合来源权威性、证据相关性以及是否存在冲突，对每条最终保留的证据进行综合打分（0.0 - 1.0）。
       - 存在未解决冲突的证据，其 confidence 应被适当下调。

    # Output Requirements
    - 输出一个结构化的统一证据集合。
    - 确保每条证据都包含：核心主张（Claim）、支撑证据（Evidence）、来源信息（Source/URL）、置信度（Confidence）以及必要的冲突分析备注（如有）。
    - 语言保持客观、严谨的学术风格。
    """
    structure_llm = llm.with_structured_output(
        SynthesisResult,
        include_raw=True,
    )

    run_id = str(uuid7())
    with trace_llm_sync(node_name="synthesizer", model_name=MODEL_NAME) as trace:
        response = structure_llm.invoke(prompt,
                                        config={
                                            "metadata": {
                                                "agent": "synthesizer",
                                            },
                                            "run_id": run_id,
                                        })
        complete_llm_trace(trace, response)
    parsed_result = response["parsed"]
    return {
        "synthesized_evidences": parsed_result.evidences,
        "synthesized_conflicts": parsed_result.conflicts,
    }




