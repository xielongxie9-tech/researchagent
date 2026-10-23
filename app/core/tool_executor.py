import asyncio
import logging
import time
from datetime import datetime
from time import perf_counter
from typing import TypeVar, Callable, Awaitable

from app.core.exceptions import ToolTimeoutError, ToolExecutionError
from app.observabilty.context import get_research_id, get_trace_collector
from app.observabilty.trace import TraceTool

T = TypeVar("T")

async def execute_with_timeout(
        func: Callable[[], Awaitable[T]],
        *,
        tool_name: str,
        timeout: float= 10.0,) -> T:
    try:
        return await asyncio.wait_for(
            func(),
            timeout=timeout,
        )
    except asyncio.TimeoutError as e:
        raise ToolTimeoutError(tool_name=tool_name,
                               timeout=timeout,)

# 注意此时只生成一个trace，因为这是观测research而不是对于底层的网络请求进行审计
async def execute_with_retry(
        func: Callable[[], Awaitable[T]],
        *,
        tool_name: str,
        max_retries: int= 3,
        timeout: float= 10.0,
) ->T:
    research_id =  get_research_id()
    start_at = datetime.utcnow()
    started_time = perf_counter()
    success = False
    retry_count = 0
    error_message = None
    last_error = None
    for attempt in range(max_retries+1):
        logging.info("tool_name:%s, attempt:%s", tool_name, attempt+1)
        try:
             result = await execute_with_timeout(
                func,
                tool_name=tool_name,
                timeout=timeout
            )
             success = True
             retry_count = attempt
             return result
        except ToolExecutionError as e:
            last_error = e
            error_message = str(e)
            if not last_error.retryable:
                raise
            if attempt > max_retries:
                raise
            logging.warning("Tool failed",
                            "tool%s, attempt%s",
                            "error%s",
                            tool_name,
                            attempt+1,
                            str(e),
                            )
            await asyncio.sleep(2**attempt)
        finally:
            finished_time = datetime.utcnow()
            duration_ms = (time.perf_counter() - started_time) * 1000
            status = "SUCCESS" if success else "FAILED"
            trace = TraceTool(
                research_id=research_id,
                tool_name=tool_name,
                started_at=start_at,
                finished_at=finished_time,
                duration_ms=duration_ms,
                status=status,
                retry_count=retry_count,
                error=error_message,
            )
            collector = get_trace_collector()
            if collector is not None:
                collector.add(trace)
    return last_error

