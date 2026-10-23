from datetime import datetime
import time

from observabilty.context import get_research_id, get_trace_collector
from observabilty.trace import TraceLLM
from observabilty.usage import extract_usage


async def llm_invoke(model, messages, *, node_name: str ):
    started_at = datetime.utcnow()
    start = time.perf_counter()
    try:
        response = await model.ainvoke(messages)
        usage = extract_usage(response)
        finished_at = datetime.utcnow()
        duration_ms = (time.perf_counter() - start) * 1000
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)
        trace = TraceLLM(
            research_id=get_research_id(),
            node_name=node_name,
            model_name=model.name,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=usage.get("total_tokens", input_tokens+output_tokens),
            status="SUCCESS",
            )
        collector = get_trace_collector()
        if collector is not None:
            collector.add(trace)
        return response
    except Exception as e:
        duration_ms = (time.perf_counter() - start) * 1000
        trace = TraceLLM(
            research_id=get_research_id(),
            node_name=node_name,
            model_name=model.__class__.__name__,
            started_at=started_at,
            finished_at=datetime.utcnow(),
            duration_ms=duration_ms,
            error=str(e),
            status="FAILED",
            )
        collector = get_trace_collector()
        if collector is not None:
            collector.add(trace)
        raise
