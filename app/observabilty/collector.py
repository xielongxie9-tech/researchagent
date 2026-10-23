from app.db.models import AgentTrace
from app.db.repository.trace_repository import TraceRepository
from app.observabilty.persistence import tool_trace_to_model, node_trace_to_model, llm_trace_to_model
from app.observabilty.trace import TraceTool, TraceNode, TraceLLM


class TraceCollector:
    def __init__(self):
        self.traces = []
    def add(self, trace : AgentTrace):
        self.traces.append(trace)

    def get_all(self):
        return list(self.traces)

    def clear(self):
        self.traces.clear()

    async def persist(self, repository: TraceRepository):
        for trace in self.traces:
            if isinstance(trace, TraceTool):
                model = tool_trace_to_model(trace)
                await repository.create_trace(
                    trace=model,
                )
            elif isinstance(trace, TraceNode):
                model = node_trace_to_model(trace)
                await repository.create_trace(
                    trace=model,
                )
            elif isinstance(trace, TraceLLM):
                model = llm_trace_to_model(trace)
                await repository.create_trace(
                    trace=model,
                )
            else:
                continue
    def get_llm_trace(self):
        return [
            trace for trace in self.traces
            if isinstance(trace, TraceLLM)
        ]

    def get_tool_trace(self):
        return [
            trace for trace in self.traces if isinstance(trace, TraceTool)
        ]

    def get_node_trace(self):
        return [
            trace for trace in self.traces if isinstance(trace, TraceNode)
        ]
    def get_llm_count(self):
        return len(
            self.get_llm_trace()
        )
    def get_tool_count(self):
        return len(
            self.get_tool_trace()
        )
    def get_total_tokens(self):
        llm_traces = self.get_llm_trace()
        total_research_tokens = sum(trace.total_tokens for trace in llm_traces if trace.node_name == "researcher")
        return total_research_tokens

    def summarization_traces(self):
        node_traces = self.get_node_trace()
        llm_traces = self.get_llm_trace()
        tool_traces = self.get_tool_trace()
        return {
            "llm_calls":len(llm_traces),
            "tool_calls":len(tool_traces),
            "node_calls":len(node_traces),
            "input_tokens" : sum(trace.input_tokens for trace in llm_traces),
            "output_tokens" :sum(trace.output_tokens for trace in llm_traces),
            "total_tokens" : sum(trace.input_tokens+trace.output_tokens for trace in llm_traces),
            "tool_retry" : sum(trace.retry_count for trace in tool_traces),
            "llm_lentency_ms" : sum(trace.duration_ms for trace in llm_traces),
            "tool_lentency_ms" : sum(trace.duration_ms for trace in tool_traces),
            "node_lentency_ms" : sum(trace.duration_ms for trace in node_traces),
        }