from __future__ import annotations

from _contextvars import ContextVar
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.observabilty.collector import TraceCollector

# contextvar让异步的任务拥有自己的上下文
research_id_context : ContextVar[str | None] = ContextVar("research_id",default=None)
# 在上下文中增加trace_collector
trace_collector_context : ContextVar["TraceCollector" | None] = ContextVar("trace_collector", default=None)

def set_research_id(research_id: str):
    return research_id_context.set(research_id)


def get_research_id() ->str|None:
    return research_id_context.get()

# 每次设置contextvar的时候都会将你之前做了什么保存为token，然后将token保存起来，使用reset就可以恢复整个上下文
def reset_research_id(token):
    if token is not None:
        research_id_context.reset(token)


def set_trace_collector(collector: TraceCollector):
    return trace_collector_context.set(collector)

def get_trace_collector() -> TraceCollector|None:
    return trace_collector_context.get()

# reset方法的作用将当复用一个协程执行不同的任务的时候如果不在set之后reset的话，那么最终的执行的后面的任务的数据会被污染，
# 最终导致后面协程获得的数据和期望的数据不一致
def reset_trace_collector(token):
    if token is not None:
        trace_collector_context.reset(token)
