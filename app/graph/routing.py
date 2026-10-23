from langgraph.types import Send

from app.config.constants import MAX_RESEARCH_ITERATIONS
from app.graph.state import ResearchState

# supervisor进行fanout多个任务
def distribute_task(state: ResearchState):

    tasks = state.get(
        "research_tasks",
        []
    )

    return [
        Send(
            "researcher",
            {
                "curr_task": task,
                "research_messages": [],
                "research_id": state.get("research_id"),
                "query": state.get("query", ""),
                "review_result": state.get("review_result", ""),
                "searched_queries": state.get("searched_queries", []),
                "evidences": state.get("evidences", []),
                "retrieval_round": state.get("retrieval_round", 0),
                "max_retrieval_rounds": state.get("max_retrieval_rounds", 3),
                "research_rounds": state.get("research_rounds", 0),
            }
        )
        for task in tasks
    ]


def review_router(state: ResearchState):

    passed = state.get(
        "review_passed",
        False
    )

    iterations = state.get(
        "research_iterations",
        0
    )

    if passed:
        return "writer"

    max_iterations = state.get(
        "max_iterations",
        MAX_RESEARCH_ITERATIONS,
    )

    if iterations >= max_iterations:
        return "writer"

    return "supervisor"

def router_after_node(state: ResearchState):
    if state["status"] == "FAILED":
        return "failed"
    else:
        return "continue"
