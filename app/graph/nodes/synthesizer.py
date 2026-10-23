
from app.agents.synthesizer import synthesizer
from app.graph.state import ResearchState
from app.observabilty.trace import traced_node


@traced_node("synthesizer")
# 进行总结的节点
def synthesizer_node(state: ResearchState) -> ResearchState:
    """
    对于最终的证据进行总结
    """
    evidences = state.get("research_results", [])
    synthesizer_result = synthesizer(evidences=evidences)

    return {
        "synthesized_evidences": synthesizer_result["synthesized_evidences"],
        "synthesized_conflicts" : synthesizer_result["synthesized_conflicts"],
        "status": "SYNTHESIZER",
    }




