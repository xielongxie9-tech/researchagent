
class ResearchAgentException(Exception):
    """
    research agent 基础异常
    """
    def __init__(self,
                 message: str,
                 *,
                 code: str= "Research_Agent_ERROR",
                 retryable = False):
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable


class ToolExecutionError(ResearchAgentException):
    """
    tool的调用异常
    """
    def __init__(self,
                 message: str,
                 *,
                 tool_name: str,
                 code: str= "Tool_Execution_ERROR",
                 retryable = True):
        super().__init__(message)
        self.tool_name = tool_name

class ToolTimeoutError(ToolExecutionError):
    """
    tool调用超时异常
    """
    def __init__(self,
                 tool_name: str,
                 timeout: float):
        super().__init__(message=(
            f"tool_name:{tool_name}"
            f"timeout:{timeout}"
        ),
            tool_name=tool_name,
            retryable= True,
        )
        self.timeout = timeout

class LLMExecutionError(ResearchAgentException):
    """
    llm的调用异常
    """
    def __init__(self,
                 message: str,
                 *,
                 retryable = True):
        super().__init__(message,
                         code="llm execution error",
                         retryable=retryable)