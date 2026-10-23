from langsmith import uuid7

from app.schemas.common import ResearchTaskPlan
from app.config.model import llm
from app.config.model import MODEL_NAME
from app.observabilty.trace import trace_llm_sync, complete_llm_trace


def supervisor(research_brief: str, research_iterations: int, review_result :str, research_gaps_test :str = "")  -> dict:
    prompt = f"""
    你是一名科研 Supervisor Agent。
    
    研究目标：
    
    {research_brief}
    
    当前的研究的缺口为：
    
    {research_gaps_test}
    
    当前研究轮次：
    
    {research_iterations}
    
    Reviewer 的反馈：
    
    {review_result}
    
    请规划下一轮科研任务。
    
    要求：
    
    1. 优先解决 Reviewer 指出的信息缺口
    2. 不要重复已经充分研究的内容
    3. 每个任务必须可以独立执行
    4. 每个任务必须明确具体研究目标
    5. 最多生成 3 个任务
    6.优先完成研究缺口优先级高的任务
    只输出结构化研究任务。
    """

    structured_llm = llm.with_structured_output(
        ResearchTaskPlan,
        include_raw=True,
    )

    run_id = str(uuid7())
    with trace_llm_sync(node_name="supervisor", model_name=MODEL_NAME) as trace:
        response = structured_llm.invoke(prompt,
                                         config={
                                             "metadata": {
                                                 "agent": "supervisor",
                                             },
                                             "run_id": run_id,
                                         })
        complete_llm_trace(trace, response)
    parsed_result = response["parsed"]
    tasks = [
        task.research_topic
        for task in parsed_result.tasks
    ]

    return {
        "research_tasks": tasks,
        "research_iterations": research_iterations + 1
    }



