from dataclasses import dataclass

from pydantic import BaseModel, Field


@dataclass
class EvaluationCaseResult:

    case_id: str

    query: str

    research_id: str | None

    status: str

    answer: str | None

    answer_length: int

    keyword_score: float

    quality_passed: bool

    llm_calls: int

    tool_calls: int

    node_calls: int

    input_tokens: int

    output_tokens: int

    total_tokens: int

    tool_retries: int

    llm_latency_ms: float

    tool_latency_ms: float

    node_latency_ms: float

    correctness_score: float

    relevance_score: float

    completeness_score: float

    citation_score: float

    judge_overall_score: float

    judge_passed: bool

    judge_input_tokens: int

    judge_output_tokens: int

    judge_total_tokens: int

    retrieval_rounds: int

    retrieved_evidence_count: int

    unique_query_count: int

    retrieval_stop_reason: str

    citation_correctness_score : float
    citation_correctness_rate : float
    citation_supported_count : int
    citation_count : int
    citation_judge_tokens : int

    evidence_count: int

    average_retrieval_score: float

    domain_count: int

    hybrid_evidence_count : int

    retrieval_mode : str
    vector_retrieval_count : int
    web_retrieval_count : int
    fused_retrieval_count : int
    reranked_evidence_count : int
    error: str | None = None




class JudgeEvaluation(BaseModel):
    correctness_score : float = Field(
        ge=0,
        le=10,
        description="How factually correct the answer is"
            "with respect to the provided reference points."
    )

    relevance_score : float = Field(
        ge=0,
        le=10,
        description=("How directly the answer addresses "
            "the user's query.")
    )
    completeness_score : float = Field(
        ge=0,
        le=10,
        description=("How directly the answer addresses "
            "the user's query.")
    )
    citation_coverage_score : float = Field(
        ge=0,
        le=10,
        description=("How well important factual claims "
        "are accompanied by citations or "
        "source attribution.")
    )
    reasoning : str = Field(  description=(
            "Concise explanation of the scores."
        ),)