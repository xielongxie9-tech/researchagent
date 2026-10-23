class RunMetrics:
    """
    判断agent实际运行效果的类
    """
    input_tokens : int = 0
    output_tokens : int = 0
    tool_calls : int = 0
    iterations : int = 0
    latency : float = 0

