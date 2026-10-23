import json
from pathlib import Path

# 解析json文件返回python对象
def load_report(path: str):
    json.loads(
        Path(path).read_text(encoding="utf-8")
    )

# 对于对象进行对比
def compare_retrieval_mode(retrieval_report : dict[str, str]):
    results = []
    for mode,path in retrieval_report.items():
        report = load_report(path)
        results.append({
            "mode" : mode,
            "success_rate" : report.get("success_rate", 0.0),
            "judge_score" : report.get("judge_score", 0.0),
            "citation_correctness" : report.get("citation_correctness", 0.0),
            "total_tokens" : report.get("total_tokens", 0),
            "llm_calls" : report.get("total_llm_calls", 0),
            "tool_calls" : report.get("total_tool_calls", 0),
            "evidence_count" : report.get("total_evidence_count", 0),
        })
    return results