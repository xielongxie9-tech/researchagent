import operator
from typing import TypedDict, Annotated, Literal


from app.schemas.common import ResearchEvidence, SynthesizedEvidence, EvidenceConflict, SynthesisResult, ResearchGap, \
    Citation
from evaluation.datasets.models import Evidence


def max_value(left, right):
    return max(left, right)


class ResearchState(TypedDict, total=False):
    """
    Research Agent 全局状态
    """

    # ==========================
    # 用户输入
    # ==========================

    query: str

    # ==========================
    # Planner
    # ==========================

    research_brief: str
    research_gaps : list[ResearchGap]

    # ==========================
    # Supervisor
    # ==========================

    research_tasks: list[str]
    # 使用lambda表示最后写入的胜出（用完即弃）
    curr_task: Annotated[str, lambda x, y: y]

    # ==========================
    # Researcher
    # ==========================

    research_results: Annotated[
        list[ResearchEvidence],
        operator.add
    ]

    research_messages: Annotated[
        list[ResearchEvidence],
        operator.add]

    # Synthesizer

    # 总结的结论
    synthesized_evidences: list[SynthesizedEvidence]
    # 总结的冲突
    synthesized_conflicts: list[EvidenceConflict]
    # 总结的冲突加结论的封装结果
    synthesis_results: SynthesisResult
    # ==========================
    # Reviewer
    # ==========================

    review_result: str

    review_passed: bool

    # ==========================
    # Loop Control
    # ==========================

    research_iterations: int

    max_iterations: int

    # ==========================
    # Writer
    # ==========================

    final_report: str

    #单个research_llm的内部的迭代轮数
    research_rounds : Annotated[int, operator.add]

    # iterations
    iterations : int

    # error
    error : str | None

    # # final_answer
    # final_answer : str

    # research_id
    research_id : str
    # graph status
    status : Annotated[str, lambda x, y: y]
    # failed
    error_code : str | None
    failed_node : str | None
    failed_tool : str | None
    retry_count : int
    # duration_ms
    _node_duration_ms : float | None

    evidences : Annotated[list[Evidence], operator.add]

    citations : Annotated[list[Citation], operator.add]

    searched_queries : Annotated[list[str], operator.add]

    retrieval_round : Annotated[int, max_value]

    max_retrieval_rounds : int

    retrieval_stop_reson : Annotated[str, lambda x, y: y]
    retrieval_metrics : Annotated[list[dict], operator.add]
