import argparse
import asyncio

from evaluation.datasets.dataset import (
    EVALUATION_DATASET,
)

from evaluation.datasets.report import (
    build_report,
    save_report,
)

from evaluation.datasets.runner import (
    EvaluationRunner,
)


async def main(
    experiment_name: str,
    output_path: str,
):

    runner = EvaluationRunner()

    try:

        results = (
            await runner.run_dataset(
                EVALUATION_DATASET
            )
        )

        report = build_report(
            experiment_name=(
                experiment_name
            ),

            results=results,
        )

        save_report(
            report,
            output_path,
        )

        print(
            "\n"
            + "=" * 60
        )

        print(
            "Evaluation completed"
        )

        print(
            f"Experiment: "
            f"{experiment_name}"
        )

        print(
            f"Cases: "
            f"{report['total_cases']}"
        )

        print(
            f"Success Rate: "
            f"{report['success_rate']:.2%}"
        )

        print(
            f"Quality Pass Rate: "
            f"{report['quality_pass_rate']:.2%}"
        )

        print(
            f"LLM Calls: "
            f"{report['total_llm_calls']}"
        )

        print(
            f"Tool Calls: "
            f"{report['total_tool_calls']}"
        )

        print(
            f"Total Tokens: "
            f"{report['total_tokens']}"
        )

        print(
            f"Report: "
            f"{output_path}"
        )

    finally:

        await runner.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--name",
        required=True,
        help="Experiment name",
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output JSON path",
    )

    args = parser.parse_args()

    asyncio.run(
        main(
            experiment_name=args.name,
            output_path=args.output,
        )
    )