
from app.agents.writer import writer
from app.graph.state import ResearchState
from app.observabilty.trace import traced_node
from app.config.setting import get_settings
from evaluation.datasets.models import Evidence


@traced_node("writer")
def writer_node(state: ResearchState) -> ResearchState:

    #获取研究简介
    research_brief = state["research_brief"]
    # 获取最终的研究结果
    final_results = state["research_results"]
    # 获取总结之后的证据
    synthesized_evidences = state["synthesized_evidences"]
    writer_result = writer(research_brief=research_brief,
                           final_results=final_results,
                           synthesized_evidences=synthesized_evidences,
                           evidences=state["evidences"])
    return {
        "final_report" : writer_result.get("final_report", ""),
        "status": "WRITER",
    }
