from datetime import datetime

from app.observabilty.trace import TraceLLM, TraceTool, TraceNode



def summarize_api_traces(
    traces: list[dict],
) -> dict:

    llm_traces = [
        trace
        for trace in traces
        if trace["trace_type"] == "LLM"
    ]

    tool_traces = [
        trace
        for trace in traces
        if trace["trace_type"] == "TOOL"
    ]

    node_traces = [
        trace
        for trace in traces
        if trace["trace_type"] == "NODE"
    ]

    return {
        "llm_calls":
            len(llm_traces),

        "tool_calls":
            len(tool_traces),

        "node_calls":
            len(node_traces),

        "input_tokens":
            sum(
                trace.get(
                    "input_tokens",
                    0,
                )
                for trace in llm_traces
            ),

        "output_tokens":
            sum(
                trace.get(
                    "output_tokens",
                    0,
                )
                for trace in llm_traces
            ),

        "total_tokens":
            sum(
                trace.get(
                    "total_tokens",
                    0,
                )
                for trace in llm_traces
            ),

        "tool_retries":
            sum(
                trace.get(
                    "retry_count",
                    0,
                )
                for trace in tool_traces
            ),

        "llm_latency_ms":
            sum(
                trace.get(
                    "duration_ms",
                    0,
                )
                or 0
                for trace in llm_traces
            ),

        "tool_latency_ms":
            sum(
                trace.get(
                    "duration_ms",
                    0,
                )
                or 0
                for trace in tool_traces
            ),

        "node_latency_ms":
            sum(
                trace.get(
                    "duration_ms",
                    0,
                )
                or 0
                for trace in node_traces
            ),
    }


def traces_from_api(traces : list[dict]):
    result = []

    for trace in traces:
        trace_type = trace['trace_type']
        if trace_type == "LLM":
            result.append(
                TraceLLM(
                    research_id=
                    trace["research_id"],

                    node_name=
                    trace["node_name"],

                    model_name=
                    trace.get("model_name")
                    or "",

                    started_at=datetime.fromisoformat(
                        trace["started_at"]),
                    finished_at=None,

                    duration_ms=
                    trace.get("duration_ms"),

                    input_tokens=
                    trace.get(
                        "input_tokens",
                        0,
                    ),

                    output_tokens=
                    trace.get(
                        "output_tokens",
                        0,
                    ),

                    total_tokens=
                    trace.get(
                        "total_tokens",
                        0,
                    ),

                    status=
                    trace["status"],

                    error=
                    trace.get("error"),
                )
            )
        elif trace_type == "TOOL":
            result.append(
                TraceTool(
                    research_id=
                    trace["research_id"],

                    tool_name=
                    trace.get(
                        "tool_name"
                    )
                    or "",

                    started_at=datetime.fromisoformat(
                        trace["started_at"]),

                    finished_at=None,

                    duration_ms=
                    trace.get(
                        "duration_ms"
                    ),

                    status=
                    trace["status"],

                    retry_count=
                    trace.get(
                        "retry_count",
                        0,
                    ),

                    error=
                    trace.get("error"),
                )
            )

        elif trace_type == "NODE":
            result.append(
                TraceNode(
                    research_id=
                    trace["research_id"],

                    node_name=
                    trace.get(
                        "node_name"
                    )
                    or "",

                    started_at=datetime.fromisoformat(
                        trace["started_at"]),

                    finished_at=None,

                    duration_ms=
                    trace.get(
                        "duration_ms"
                    ),

                    status=
                    trace["status"],

                    error=
                    trace.get("error"),
                )
            )
        return result


def summarize_evidence(
    evidences,
) -> dict:

    if not evidences:

        return {
            "evidence_count": 0,
            "average_retrieval_score": 0.0,
            "source_count": 0,
        }

    source_set = {
        evidence.source
        for evidence in evidences
    }

    average_score = (
        sum(
            evidence.retrieval_score
            for evidence in evidences
        )
        / len(evidences)
    )

    return {
        "evidence_count":
            len(evidences),

        "average_retrieval_score":
            round(
                average_score,
                4,
            ),

        "source_count":
            len(source_set),
        
        "retrieval_type" : "hybrid",
    }

def hybrid_evidence_count(
    evidences,
) -> int:

    return sum(
        1
        for evidence
        in evidences
        if (
            "vector"
            in evidence.source
            and
            "tavily"
            in evidence.source
        )
    )