
def calculate_citation_correctness(verification_results):
    if not verification_results:
        return {
            "score" : 0.0,
            "supported_count" : 0.0,
            "citation_count" : 0.0,
            "correctness_rate" : 0.0,
        }
    supported_count = sum(
        1 for result in verification_results if result["supported"]
    )
    total_count = len(verification_results)
    score = sum(
        result["score"] for result in verification_results
    ) / total_count

    return{
        "score" : score,
        "supported_count" : supported_count,
        "citation_count" : total_count,
        "correctness_rate" : score / total_count,
    }

def calculate_citation_quality(
    coverage_rate: float,
    correctness_rate: float,
) -> float:

    return round(
        coverage_rate
        * correctness_rate,
        4,
    )