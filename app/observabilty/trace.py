from contextlib import asynccontextmanager, contextmanager
from datetime import datetime
import inspect
import time
from dataclasses import dataclass
from functools import wraps

from app.observabilty.context import get_trace_collector, get_research_id
from app.observabilty.usage import extract_usage


@dataclass
class TraceNode:
    research_id : str
    node_name : str
    started_at : datetime
    # 带默认值的字段必须放在所有的没有默认值的字段之后
    duration_ms : float | None = None
    status : str = "RUNNING"
    finished_at: datetime | None = None
    error : str|None = None


@dataclass
class TraceTool:
    research_id : str
    tool_name : str
    started_at : datetime
    duration_ms : float
    # 带默认值的字段必须放在所有的没有默认值的字段之后
    status : str = "RUNNING"
    retry_count : int = 0
    finished_at: datetime | None = None
    error : str|None = None

@dataclass
class TraceResearch:
    research_id : str
    started_at : datetime
    duration_ms: float
    status : str
    finished_at : datetime | None = None
    error : str|None = None

@dataclass
class TraceLLM:
    research_id : str
    model_name : str
    node_name : str
    started_at : datetime
    duration_ms : float| None = None
    # 带默认值的字段必须放在所有的没有默认值的字段之后
    input_tokens : int = 0
    output_tokens : int = 0
    total_tokens : int = 0
    status : str = "RUNNING"
    finished_at: datetime | None = None
    error : str|None = None


# 初始化trace节点
# 设置隔离的上下文任务管理器
@asynccontextmanager
async def trace_node(
        node_name: str,
        research_id: str | None = None,
):
    research_id = research_id or get_research_id()
    if research_id is None:
        raise RuntimeError(
            "research_id is not found"
        )
    started_at = datetime.utcnow()
    # 使用time.perf_counter()来获取高精度的时间戳
    started = time.perf_counter()
    trace = TraceNode(
        research_id=research_id,
        node_name=node_name,
        started_at=started_at,
    )
    try:
        yield trace
        trace.status = "SUCCESS"
    except Exception as e:
        trace.error = str(e)
        trace.status = "FAILED"
        raise
    finally:
        trace.finished_at = datetime.utcnow()
        trace.duration_ms = (time.perf_counter() - started) * 1000

# 使用动态代理技术将所有的node中添加耗时参数
# 创建装饰器工厂
def traced_node(node_name: str):
    # 定义装饰器
    def decorator(func):
        # 将被装饰器装饰的函数进行重写（动态代理）
        @wraps(func)
        async def wrapper(state):
            research_id = state["research_id"]
            trace = None
            try:
                async with trace_node(node_name, research_id=research_id) as trace:
                    result = func(state)
                    if inspect.isawaitable(result):
                        result = await result
                    return result
            finally:
                collector = get_trace_collector()
                if collector and trace is not None:
                    # trace 与节点执行过程共享同一个对象，退出上下文后保留最终状态。
                    collector.add(trace)
        return wrapper
    return decorator

@contextmanager
def trace_llm_sync(
        node_name: str,
        model_name: str
):
    research_id = get_research_id()
    if research_id is None:
        raise RuntimeError(
            "research_id is not found"
        )
    llm_trace = TraceLLM(
        research_id=research_id,
        node_name=node_name,
        model_name=model_name,
        started_at=datetime.utcnow(),
    )
    started_at = time.perf_counter()
    try:
        yield llm_trace
        llm_trace.status = "SUCCESS"
    except Exception as e:
        llm_trace.status = "FAILED"
        llm_trace.error = str(e)
        raise
    finally:
        llm_trace.finished_at = datetime.utcnow()
        llm_trace.duration_ms = (time.perf_counter() - started_at) * 1000
        collector = get_trace_collector()
        if collector:
            collector.add(llm_trace)

@asynccontextmanager
async def trace_llm_async(
        node_name: str,
        model_name: str
):
    research_id = get_research_id()
    if research_id is None:
        raise RuntimeError("research_id is not found")
    trace = TraceLLM(
        research_id=research_id,
        node_name=node_name,
        model_name=model_name,
        started_at=datetime.utcnow(),
    )
    started_at = time.perf_counter()
    try:
        yield trace
        trace.status = "SUCCESS"
    except Exception as e:
        trace.error = str(e)
        trace.status = "FAILED"
        raise
    finally:
        trace.finished_at = datetime.utcnow()
        trace.duration_ms = (time.perf_counter() - started_at) * 1000
        collector = get_trace_collector()
        if collector:
            collector.add(trace)

def complete_llm_trace(
        trace: TraceLLM,
        response,
):
    usage = extract_usage(response)
    trace.input_tokens = usage.get("input_tokens", 0)
    trace.output_tokens = usage.get("output_tokens", 0)
    trace.total_tokens = usage.get("total_tokens", trace.input_tokens+trace.output_tokens)
