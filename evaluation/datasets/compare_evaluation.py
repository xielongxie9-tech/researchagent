import json

from evaluation.datasets.report import (
    compare_reports,
)


def load_json(
    path: str,
):

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


if __name__ == "__main__":

    baseline = load_json(
        "evaluation/baseline.json"
    )

    optimized = load_json(
        "evaluation/optimized.json"
    )

    comparison = (
        compare_reports(
            baseline,
            optimized,
        )
    )

    print(
        "\n"
        + "=" * 60
    )

    print(
        "Baseline vs Optimized"
    )

    print(
        f"LLM Calls Reduction: "
        f"{comparison['llm_calls_reduction']:+.2%}"
    )

    print(
        f"Tool Calls Reduction: "
        f"{comparison['tool_calls_reduction']:+.2%}"
    )

    print(
        f"Token Reduction: "
        f"{comparison['token_reduction']:+.2%}"
    )

    print(
        f"Retry Reduction: "
        f"{comparison['retry_reduction']:+.2%}"
    )

    print(
        f"Quality Pass Rate Change: "
        f"{comparison['quality_pass_rate_change']:+.2%}"
    )

    print(
        f"Judge Overall Score Change:"
        f"{comparison['judge_overall_score_change']:+.2%}"
    )

    print(
        f"Judge Pass Rate Change:"
        f"{comparison['judge_pass_rate_change']:+.2%}"
    )

    print(
        f"Citation Correctness Score Change: "
        f"{comparison['citation_correctness_change']:+.2f}"
    )

    print(
        f"Citation Correctness Rate Change: "
        f"{comparison['citation_correctness_rate_change']:+.2%}"
    )
    print(
        f"Hybrid Evidence Rate Change: "
        f"{comparison['hybrid_evidence_rate_change']:+.2%}"
    )