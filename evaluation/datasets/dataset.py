from dataclasses import dataclass

# 使用frozen本类的实例设置为不可变的对象
@dataclass(frozen=True)
class EvaluationCase:
    case_id : str
    query : str
    max_iterations : int
    expected_keywords : tuple[str,...] = (
    )
    min_answer_length : int=200
    reference_points : tuple[str,...] = ()
    citation_required : bool= True


EVALUATION_DATASET = [

    EvaluationCase(
        case_id="langgraph_001",

        query=(
            "请介绍 LangGraph 中 "
            "StateGraph、Node 和 Conditional Edge "
            "的作用，以及它们之间是如何协作的。"
        ),

        max_iterations=3,

        expected_keywords=(
            "StateGraph",
            "Node",
            "Conditional Edge",
        ),

        min_answer_length=200,
        reference_points=("StateGraph 用于定义和组织图工作流。",
        "Node 表示具体执行步骤，通常由函数实现。",
        "Edge 描述节点之间的执行关系。",
        "Conditional Edge 根据状态或条件决定下一步执行路径。",
        "多个节点可以围绕共享 State 协作。",),
        citation_required=True,
    ),

    EvaluationCase(
        case_id="mcp_001",

        query=(
            "请介绍 MCP 的基本架构，以及 "
            "MCP Client、MCP Server 和 Tool "
            "之间的调用流程。"
        ),

        max_iterations=3,

        expected_keywords=(
            "MCP",
            "Client",
            "Server",
            "Tool",
        ),
        min_answer_length=200,
        reference_points=("日志用于记录系统执行过程中发生的事件。",
        "Trace 用于描述一次 Agent 执行的完整链路。",
        "可以区分 Node、Tool 和 LLM 三类 Trace。",
        "Node Trace可以用来记录Node节点的耗时和开始时间和结束时间等情况",
        "LLM Trace 可以记录 Token 和模型耗时。",
        "Tool Trace 可以记录 Tool 调用次数、耗时和重试次数。",
        "research_id 可以用于关联同一次 Research 的执行信息。",),
        citation_required=True
    ),

    EvaluationCase(
        case_id="agent_obs_001",

        query=(
            "请介绍一个多智能体 Research Agent "
            "应该如何进行日志、Trace、Token 和 "
            "Tool 调用次数的可观测性设计。"
        ),

        max_iterations=3,

        expected_keywords=(
            "Trace",
            "Token",
            "Tool",
            "日志",
        ),

        min_answer_length=200,
        reference_points=("日志用于记录整个系统执行过程中发生的事件",
                          "评估日志和Trace以及Token设计的是否合理"),
        citation_required = True,
        ),
]