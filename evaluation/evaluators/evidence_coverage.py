from app.config.model import llm

# 评估evidence支持的claim和无evidence支持的claim
def evaluator_evidence_coverage(
        evidence_support_claims : list[str],
        all_claims : list[str],
):
    if all_claims == 0 or evidence_support_claims == 0 :
        return 0

    evidence_support_claims_set = set(evidence_support_claims)
    all_claims_set = set(all_claims)

    return len(evidence_support_claims_set)/len(all_claims_set)


# 判断evidence是否支持claim
def evaluate_evidence(
        claim: str,
        evidence: str,
):
    prompt = f"""
    你是一名科研事实核验专家。
    请判断evidence是否支持claim。
    evidence为: {evidence}
    claim为: {claim}
    输出：
    SUPPORTED
    或者
    UNSUPPORTED
    只允许输出一个结果。
    """
    result = llm.invoke(prompt)
    content = result.content.strip()

    return {
        "supported" : (
            content == "SUPPORTED"
        )
    }