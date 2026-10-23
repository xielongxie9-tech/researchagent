# 评估方法调用正确的指标
def evaluate_tool_calls(
        actual_tool_call: list,
        expected_tool_call: list,
):
    if not expected_tool_call:
        return 1.0
    actual = set(actual_tool_call)
    expected = set(expected_tool_call)

    match = actual & expected

    return len(match) / len(expected)

# 评估方法调用的参数是否正确的指标
def evaluate_too_param(
        query : str,
        expected_keywords: list,
):
    if not expected_keywords:
        return  1.0

    matched_keywords = [keyword for keyword in expected_keywords if keyword in query.lower()]

    return len(matched_keywords) / len(expected_keywords)