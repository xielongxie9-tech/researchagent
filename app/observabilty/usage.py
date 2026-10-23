

def get_row_message(response):
    """
    从普通的aimessage获取信息
    或者从with_structured_output(include_row=True)获取信息
    """
    if isinstance(response, dict):
        row_message = response.get("raw")
        if row_message is None:
            row_message = response.get("row")
        if row_message is not None:
            return row_message
    return response


def extract_usage(
        response
) -> dict:
    row_message = get_row_message(response)
    usage = getattr(row_message, "usage_metadata", None)
    if not usage:
        return{
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
        }
    input_tokens = int(usage.get("input_tokens", 0))
    output_tokens = int(usage.get("output_tokens", 0))
    total_tokens = int(usage.get("total_tokens", input_tokens+output_tokens))
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }
