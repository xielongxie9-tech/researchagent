import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from pyparsing import results


def build_report(
    *,
    experiment_name: str,
    results,
):

    total_cases = len(
        results
    )

    success_cases = sum(
        1
        for result in results
        if result.status
        == "COMPLETED"
    )

    quality_passed_cases = sum(
        1
        for result in results
        if result.quality_passed
    )

    return {

        "experiment_name":
            experiment_name,

        "created_at":
            datetime.now().isoformat(),

        "total_cases":
            total_cases,

        "success_cases":
            success_cases,

        "success_rate": (
            success_cases / total_cases
            if total_cases
            else 0.0
        ),

        "quality_passed_cases":
            quality_passed_cases,

        "quality_pass_rate": (
            quality_passed_cases
            / total_cases
            if total_cases
            else 0.0
        ),

        "total_llm_calls":
            sum(
                result.llm_calls
                for result in results
            ),

        "total_tool_calls":
            sum(
                result.tool_calls
                for result in results
            ),

        "total_tokens":
            sum(
                result.total_tokens
                for result in results
            ),

        "total_tool_retries":
            sum(
                result.tool_retries
                for result in results
            ),

        "case_results": [
            asdict(result)
            for result in results
        ],
        "judge_evaluated_cases": sum(
            1 for result in results if result.research_id is not None
        ),
        "avg_correctness_score" : (sum(
            result.correctness_score for result in results
        ) / len(results) if results else 0.0),
        "avg_completeness_score" : (sum(
            result.completeness_score for result in results
        ) / len(results) if results else 0.0),
        "avg_relevance_score" : (sum(
            result.relevance_score for result in results
        ) / len(results) if results else 0.0),
        "avg_citation_score" : (sum(
            result.citation_score for result in results
        )/ len(results) if results else 0.0),
        "avg_overall_score" :(sum(
           result.overall_score for result in results
        ) / len(results) if results else 0.0),
        "avg_passed_rate" : (sum(
            1 for result in results if result.judge_passed
        ) / len(results) if results else 0.0),
        "judge_total_tokens" : (sum(
            result.total_tokens for result in results
        )),
        "total_retrieval_rounds": (
            sum(
                result.retrieval_rounds
                for result in results
            )
        ),

        "total_unique_queries": (
            sum(
                result.unique_query_count
                for result in results
            )
        ),

        "total_evidence_count": (
            sum(
                result.retrieved_evidence_count
                for result in results
            )
        ),
        "avg_citation_correctness_score" : sum(
            result.citation_correctness_score for result in results ) / len(results) if results else 0.0,
        "citation_correctness_rate" : (sum(result.citation_supported_count for result in results)
                                       / sum(result.citation_count for result in results)
                                       if sum(result.citation_count for result in results) else 0.0),
        "citation_judge_tokens" : sum(result.citation_judge_tokens for result in results),
    "total_hybrid_evidence_count": (
            sum(
                result.hybrid_evidence_count
                for result in results
            )
        ),
        "hybrid_evidence_rate": (

            sum(
                result.hybrid_evidence_count
                for result in results
            )

            /

            sum(
                result.evidence_count
                for result in results
            )

            if sum(
                result.evidence_count
                for result in results
            )

            else 0.0
        ),
        "total_vector_retrievals": (
            sum(
                result.vector_retrieval_count
                for result in results
            )
        ),

        "total_web_retrievals": (
            sum(
                result.web_retrieval_count
                for result in results
            )
        ),

        "total_fused_evidence": (
            sum(
                result.fused_evidence_count
                for result in results
            )
        ),

        "total_reranked_evidence": (
            sum(
                result.reranked_evidence_count
                for result in results
            )
        ),
        "reranker_usage_rate": (
            sum(
                1
                for result in results
                if result.reranked_evidence_count
                > 0
            )
            /
            len(results)
            if results
            else 0.0
        ),

    }

def save_report(
    report: dict,
    path: str,
):

    output_path = Path(
        path
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

def reduction_rate(
    baseline: float,
    optimized: float,
):

    if baseline <= 0:

        return 0.0

    return (
        baseline - optimized
    ) / baseline

def compare_reports(
    baseline: dict,
    optimized: dict,
):

    return {

        "llm_calls_reduction": (
            reduction_rate(
                baseline[
                    "total_llm_calls"
                ],
                optimized[
                    "total_llm_calls"
                ],
            )
        ),

        "tool_calls_reduction": (
            reduction_rate(
                baseline[
                    "total_tool_calls"
                ],
                optimized[
                    "total_tool_calls"
                ],
            )
        ),

        "token_reduction": (
            reduction_rate(
                baseline[
                    "total_tokens"
                ],
                optimized[
                    "total_tokens"
                ],
            )
        ),

        "retry_reduction": (
            reduction_rate(
                baseline[
                    "total_tool_retries"
                ],
                optimized[
                    "total_tool_retries"
                ],
            )
        ),

        "quality_pass_rate_change": (
            optimized[
                "quality_pass_rate"
            ]
            -
            baseline[
                "quality_pass_rate"
            ]
        ),
        "judge_overall_score_change": (
            optimized["avg_judge_overall_score"]
            -
            baseline[
                "avg_judge_overall_score"
            ]
        ),
        "judge_pass_rate_change": (
            optimized["avg_pass_rate"]
            -
            baseline["avg_pass_rate"]
        ),
        "citation_correctness_rate_change" : (
            optimized["avg_citation_correctness_rate"]
            -
            baseline["avg_citation_correctness_rate"]
        ),
        "hybrid_evidence_rate_change": (
                optimized[
                    "hybrid_evidence_rate"
                ]
                -
                baseline[
                    "hybrid_evidence_rate"
                ]
        ),


    }

def save_markdown_report(
    report: dict,
    path: str,
):

    lines = [

        f"# {report['experiment_name']}",

        "",

        "## Summary",

        "",

        f"- Cases: {report['total_cases']}",

        f"- Success Rate: "
        f"{report['success_rate']:.2%}",

        f"- Quality Pass Rate: "
        f"{report['quality_pass_rate']:.2%}",

        f"- LLM Calls: "
        f"{report['total_llm_calls']}",

        f"- Tool Calls: "
        f"{report['total_tool_calls']}",

        f"- Total Tokens: "
        f"{report['total_tokens']}",

        "",

        "## Cases",

        "",
    ]

    for case in (
        report["case_results"]
    ):

        lines.append(
            f"### {case['case_id']}"
        )

        lines.append("")

        lines.append(
            f"- Status: "
            f"{case['status']}"
        )

        lines.append(
            f"- LLM Calls: "
            f"{case['llm_calls']}"
        )

        lines.append(
            f"- Tool Calls: "
            f"{case['tool_calls']}"
        )

        lines.append(
            f"- Total Tokens: "
            f"{case['total_tokens']}"
        )

        lines.append(
            f"- Keyword Score: "
            f"{case['keyword_score']:.2%}"
        )

        lines.append("")

    Path(path).write_text(
        "\n".join(lines),
        encoding="utf-8",
    )