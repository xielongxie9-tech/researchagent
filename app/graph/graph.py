from langgraph.constants import START, END
from langgraph.graph import StateGraph

from app.graph.nodes.synthesizer import synthesizer_node
from app.graph.nodes.planner import planner_node
from app.graph.nodes.supervisor import supervisor_node
from app.graph.nodes.research_graph import research_graph
from app.graph.nodes.reviewer import reviewer_node
from app.graph.nodes.writer import writer_node
from app.graph.routing import distribute_task, review_router
from app.graph.state import ResearchState
from app.graph.nodes.error import error_node
from app.graph.routing import router_after_node


def create_graph():
    builder = StateGraph(ResearchState)
    builder.add_node("planner", planner_node)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("researcher", research_graph)
    builder.add_node("synthesizer", synthesizer_node)
    builder.add_node("reviewer", reviewer_node)
    builder.add_node("writer", writer_node)
    builder.add_node("error", error_node)
    builder.add_edge(START,"planner")
    builder.add_edge("planner","supervisor")
    builder.add_conditional_edges("supervisor", path=distribute_task)
    builder.add_conditional_edges("researcher",
                                  path=router_after_node, path_map=
                                  {       "failed" : "error",
                                        "continue" : "synthesizer"
                                 })
    builder.add_edge("synthesizer","reviewer")
    builder.add_conditional_edges("reviewer", path=review_router)
    builder.add_edge("writer", END)
    builder.add_edge("error", END)
    return builder

