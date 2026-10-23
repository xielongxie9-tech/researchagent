
# from app.schemas.research import ResearchTaskPlan
from app.graph.state import ResearchState
from app.agents import supervisor
from app.observabilty.trace import traced_node


@traced_node("supervisor")
def supervisor_node(state: ResearchState) -> ResearchState:
    """
    supervisor_node对于planner_brief进行任务规划
    将brief拆分为多个小任务，然后返回
    """
    research_brief = state["research_brief"]

    research_iterations = state.get(
        "research_iterations",
        0
    )

    review_result = state.get(
        "review_result",
        ""
    )
    research_gaps = state.get("research_gaps", [])
    research_gaps_text = ""
    if research_gaps:
        for research_agp in research_gaps:
            if not research_agp or not research_agp.topic:
                continue
            topic = research_agp.topic
            response = research_agp.response
            priority = research_agp.priority
            research_gaps_text += f"topic {topic}: {response}  priority {priority}\n"
    # 调用底层的supervisoragent进行实际的supervisor
    supervisor_result = supervisor.supervisor(research_brief, research_iterations, review_result, research_gaps_text)
    return {
        "research_tasks": supervisor_result["research_tasks"],
        "research_iterations": supervisor_result["research_iterations"],
        "status": "SUPERVISOR",
    }




