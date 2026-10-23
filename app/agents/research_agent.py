import asyncio
import json
from datetime import datetime

from langchain_core.messages import ToolMessage
from langsmith import uuid7


from app.tools.mcp_executor import MCPExecutor
from app.agents.evidence import extra_evidence
from app.tools.mcp_client import get_shared_researcher
from app.utils.deduplication_evidence import deduplication
import time
from app.config.model import MODEL_NAME
from app.config.setting import settings
from evaluation.datasets.models import Evidence
from app.observabilty.context import get_trace_collector
from app.observabilty.trace import trace_llm_async, complete_llm_trace


async def researcher_agent(
        review_result : str,
        messages : list,
        task : str,
        max_tool_calls: int,
        evidences: list,
    ) ->dict:
        # 获取全局共享的 researcher（MCP session 只初始化一次）
        researcher = await get_shared_researcher()
        mcp_executor = MCPExecutor(researcher.tools_map)
        evidences = list(evidences or [])
        max_research_rounds = settings.max_research_rounds

        system_message = {
            "role": "system",
            "content": """
        你是一名科研 Researcher Agent。

        你的任务是围绕指定科研主题收集和分析资料。

        当任务涉及以下内容时优先使用搜索工具：

        - 最新研究
        - 最新论文
        - 技术发展
        - 最新事实
        - 具体项目
        - 最新数据

        执行研究时遵循以下规则：

        1. 先理解当前研究任务，再决定是否需要搜索。
        2. 搜索结果必须经过分析，不能简单复制。
        3. 不要重复搜索完全相同的查询。
        4. 如果已有资料已经足以回答当前任务，不要继续搜索。
        5. 每次搜索都必须解决一个新的信息缺口。
        6. 最终需要形成清晰、可用于科研报告的研究结果。
        7. 如果没有新的研究价值，应停止调用工具并直接输出研究结果。
        """
        }

        user_message = {
            "role": "user",
            "content": f"""
        当前研究任务：
        
        {task}
        
        上一轮 Reviewer 的反馈：
        
        {review_result}
        
        请完成当前研究任务。
        """
        }

        # =====================================================
        # 保存本轮 Researcher 的消息
        # =====================================================

        research_messages = list(messages)

        if not research_messages:

            research_messages = [
                user_message
            ]

        # =====================================================
        # Research Loop React的过程
        # 注意完善继续相关的功能，此处应该使用bool类型的值判断是否需要继续进行工具的调用
        # =====================================================
        run_id = str(uuid7())

        research_count = 0

        execute_tool_call_set = set()

        unique_tool_calls = []
        retrieval_metrics = []
        tool_calls = 0
        while research_count < max_research_rounds:
            research_count += 1
            t0 = time.time()
            async with trace_llm_async(node_name="researcher", model_name=MODEL_NAME) as trace:
                response = await researcher.model.ainvoke(
                    [
                        system_message,
                        *research_messages
                    ],
                    config={
                        "metadata": {
                            "agent": "researcher",
                            "task_id": run_id,
                        },
                        "run_id": run_id,
                    }
                )
                complete_llm_trace(trace, response)
            collector = get_trace_collector()
            if collector is not None:
                curr_tokens = collector.get_total_tokens()
                if curr_tokens >= settings.research_max_token:
                    print("---------------------使用的token已经超过限制——--------------")
                    break

            print(
                f"[researcher] LLM decision took {time.time() - t0:.1f}s, tool_calls={len(getattr(response, 'tool_calls', []) or [])}")
            # 保存 AIMessage的消息
            research_messages.append(
                response
            )

            # =================================================
            # 没有 Tool Call
            # 说明 Researcher 已经完成本轮研究
            # =================================================

            if not getattr(
                    response,
                    "tool_calls",
                    None
            ):
                print(
                    "\n========== Researcher 完成研究 =========="
                )

                print(
                    response.content
                )

                break

            # =================================================
            # 执行 MCP Tools
            # =================================================
            if tool_calls > max_tool_calls:
                print(f"已经达到最大的工具调用次数限制{max_tool_calls}")
                break
            remain_quote = max_tool_calls - tool_calls
            pending_tool_calls = []
            # 对于调用的工具进行去重处理
            for tool_call in response.tool_calls:
                name = tool_call["name"]
                args = tool_call["args"]
                tool_key = (
                        name + ":"
                        + json.dumps(args, sort_keys=True, ensure_ascii=False)
                )
                if tool_key not in execute_tool_call_set:
                    execute_tool_call_set.add(tool_key)
                    unique_tool_calls.append(tool_call)
                    pending_tool_calls.append(tool_call)
                else:
                    research_messages.append(
                        ToolMessage(
                            content="这个工具已经被调用过了，不要重新的调用这个工具",
                            tool_call_id=tool_call["id"]
                        )
                    )
                    continue
            calls_to_run = pending_tool_calls[:max(0, remain_quote)]
            # 打印每个即将调用的工具
            for tc in calls_to_run:
                print(f"\n正在调用工具：{tc['name']}")
                print(f"参数：{tc['args']}")
            # 并行执行所有 tool_calls，只执行一次
            tool_results = await asyncio.gather(
                *[mcp_executor.execute(tc) for tc in calls_to_run]
            )
            truncated_tool_outputs = []
            new_evidence = []

            for tc, tool_result in zip(calls_to_run, tool_results):
                tool_name = tc["name"]
                tool_output = str(tool_result.get("result", ""))
                new_evidence.extend(tool_result.get("evidence", []))
                try:
                    payload = json.loads(tool_output)
                except json.JSONDecodeError:
                    payload = {}
                if tool_name == "web_search":
                    retrieval_metrics.append({
                        "query" : payload.get("query", ""),
                        "retrieval_type" : payload.get("retrieval_type", ""),
                        "vector_count" : payload.get("vector_count", 0),
                        "web_count" : payload.get("web_count", 0),
                        "fused_count" : payload.get("fused_count", 0),
                        "reranked_count" : payload.get("reranked_count", 0),
                    })


                if len(tool_output) > settings.max_tool_output_chars:
                    tool_output = tool_output[: settings.max_tool_output_chars] + "\n\ntool_output truncated"

                truncated_tool_outputs.append(ToolMessage(
                    name=tool_name,
                    content=tool_output,
                    tool_call_id=tc["id"],
                ))
            evidences = duplication_evidences(evidences, new_evidence)
            evidences.sort(key=lambda evidence: evidence.retrieval_score, reverse=True)
            tool_calls += len(calls_to_run)
            research_messages.extend(truncated_tool_outputs)
            #     构造调用失败的ToolMessage
            failed_tool_messages = []
            for tc in pending_tool_calls[len(calls_to_run):]:
                    name = tc["name"]
                    id = tc["id"]
                    failed_tool_messages.append(ToolMessage(
                        name=name,
                        content="current tool call greater than max tool call",
                        tool_call_id=id,
                    ))
            research_messages.extend(failed_tool_messages)
        # 构造research_text获取原始网页的url
        content_messages = []
        for message in research_messages:
            if hasattr(message, "content") and message.content != "current tool call greater than max tool call":
                content_messages.append(message.content.strip())
        # 构造完整的文本
        research_text = "\n\n".join(content_messages)
        evidence_collection = extra_evidence(task=task, research_text=research_text)
        deduplication_evidence_collection = deduplication(evidence_collection.evidences or [])
        return {
            "research_messages": research_messages,
            "research_results" : deduplication_evidence_collection,
            "research_rounds" : research_count,
            "evidences" : evidences,
            "citations" : [],
            "retrieval_metrics" : retrieval_metrics,
            "retrieval_mode" :settings.RETRIEVAL_MODE,
        }

# 解析tavily_search返回的json数据
def parser_web_evidences(tool_output: str) ->list[Evidence]:
    """
    将MCP web_search返回的json数据转换位Evidence数据
    """
    payload = None
    try:
        payload = json.loads(tool_output)
    except json.decoder.JSONDecodeError:
        return []
    results = payload.get("results", [])
    evidences = []
    for item in results:
        try:
            evidence_kwargs = {
                "id": item["id"],
                "title": item["title"],
                "content": item["content"],
                "source": item["source"],
                "url": item["url"],
                "created_at": datetime.fromisoformat(item["created_at"]),
                "retrieval_score": float(item.get("retrieval_score", 0.0)),
                "retrieval_source": item.get("retrieval_source", "unknown"),
            }
            if item.get("rerank_score") is not None:
                evidence_kwargs["rerank_score"] = float(item["rerank_score"])
            evidence = Evidence(
                **evidence_kwargs,
            )
        except (TypeError, KeyError, ValueError):
            continue
        evidences.append(evidence)
    return evidences

# 对已经存在的保存的evidence进行去重之后合并
def duplication_evidences(evidences: list[Evidence], web_evidences: list[Evidence]) -> list[Evidence]:
    unique_evidences = evidences
    exist_evidences_ids = [evidence.id for evidence in evidences]
    for evidence in web_evidences:
        if evidence.id in exist_evidences_ids:
            continue
        unique_evidences.append(evidence)
        exist_evidences_ids.append(evidence.id)
    return unique_evidences
