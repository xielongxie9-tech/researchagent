
from app.graph.state import ResearchState
from app.agents.reviewer import reviewer
from app.observabilty.trace import traced_node
from app.config.setting import get_settings

settings = get_settings()
@traced_node("reviewer")        
def reviewer_node(state: ResearchState) -> ResearchState:
    """
    review节点对researcher的结果进行评估
    """
    iterations = state.get("iterations", 0)
    iterations = iterations + 1
    if iterations <= settings.max_iterations:
        research_results = state.get(
            "research_results",
            []
        )

        research_brief = state[
            "research_brief"
        ]

        synthesized_evidence = state.get(
            "synthesized_evidences", [])
        synthesized_conflicts = state.get("synthesized_conflicts", [])
        reviewer_result = reviewer(research_results=research_results, research_brief=research_brief,synthesized_evidences=synthesized_evidence, synthesized_conflicts=synthesized_conflicts)
        return {
            "review_result": reviewer_result["review_result"],
            "review_passed": reviewer_result["review_passed"],
            "iterations": iterations,
            "status": "REVIEWER",
        }
    else:
        return {
            "review_passed" : True,
            "status": "REVIEWER",
        }
