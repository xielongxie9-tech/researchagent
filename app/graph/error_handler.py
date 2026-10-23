import logging

from app.core.exceptions import ResearchAgentException


def build_error_state(*,
                      failed_node: str,
                      failed_tool: str |None= None,
                      error: str | Exception,
                      retry_count: int= 0,
                      ) -> dict:

    logger = logging.getLogger("research-agent.graph")
    if isinstance(error, ResearchAgentException):
        error_code = error.code
    else:
        error_code = "Unknown_Error"

    logger.exception(f"failed_node:{failed_node}, failed_tool:{failed_tool}, error_code:{error_code}")
    return {
        "status" : "FAILED",
        "error": str(error),
        "failed_node": failed_node,
        "failed_tool": failed_tool,
        "error_code": error_code,
        "retry_count": retry_count,
    }
