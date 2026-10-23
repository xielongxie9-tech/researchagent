from app.graph.state import ResearchState
from app.graph.nodes.research_agent import research_node
from app.observabilty.trace import traced_node


@traced_node("researcher")
async def research_graph(state: ResearchState):
    """执行单个 researcher 分支。

    外层 StateGraph 已负责并行分发和路由，此处只需执行研究节点并返回
    state update，不能再返回一个未执行的子图对象。
    """
    return await research_node(state)
