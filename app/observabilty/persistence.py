from app.db.models import AgentTrace
from app.observabilty.trace import TraceNode, TraceTool, TraceResearch, TraceLLM


def node_trace_to_model(
        trace: TraceNode,
) -> AgentTrace:
    return AgentTrace(
        research_id=trace.research_id,
        traces_type="NODE",
        node_name=trace.node_name,
        tool_name=None,
        model_name=None,
        started_at=trace.started_at,
        finished_at=trace.finished_at,
        duration_ms=trace.duration_ms,
        input_tokens=0,
        output_tokens=0,
        total_tokens=0,
        retry_count=0,
        status=trace.status,
        error=trace.error,
    )

def tool_trace_to_model(
        trace: TraceTool,
) -> AgentTrace:
    return AgentTrace(
        research_id=trace.research_id,
        traces_type="TOOL",
        node_name=None,
        tool_name=trace.tool_name,
        model_name=None,
        started_at=trace.started_at,
        finished_at=trace.finished_at,
        duration_ms=trace.duration_ms,
        input_tokens=0,
        output_tokens=0,
        total_tokens=0,
        retry_count=trace.retry_count,
        status=trace.status,
        error=trace.error,
    )

def research_trace_to_model(trace: TraceResearch) ->AgentTrace:
    return AgentTrace(
        research_id=trace.research_id,
        traces_type="RESEARCH",
        node_name=None,
        tool_name=None,
        model_name=None,
        started_at=trace.started_at,
        duration_ms=trace.duration_ms,
        input_tokens=0,
        output_tokens=0,
        total_tokens=0,
        retry_count=0,
        status=trace.status,
        finished_at=trace.finished_at,
        error=trace.error,
    )
def llm_trace_to_model(
        trace: TraceLLM,
) -> AgentTrace:
    return AgentTrace(
        research_id=trace.research_id,
        traces_type="LLM",
        node_name=None,
        tool_name=None,
        model_name=trace.model_name,
        started_at=trace.started_at,
        finished_at=trace.finished_at,
        duration_ms=trace.duration_ms,
        input_tokens=trace.input_tokens,
        output_tokens=trace.output_tokens,
        total_tokens=trace.total_tokens,
        retry_count=0,
        status=trace.status,
        error=trace.error,
    )

