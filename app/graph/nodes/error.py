from app.graph.state import ResearchState


def error_node(state: ResearchState) -> ResearchState:
    return {
        "failed_node" : state["failed_node"],
        "failed_tool" : state["failed_tool"],
        "error_code" : state["error_code"],
        "retry_count" : state["retry_count"],
        "status" : "FAILED",
        "error": state["error"],
    }
