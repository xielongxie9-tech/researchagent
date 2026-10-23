def evaluate_agent_score(tool_calling : float, retrieval: float
                 , research_completeness: float, citation_correctness: float,
                 final_answer_quality: float) -> float:
    """
     判断agent的最终评分
    """
    return tool_calling * 0.2 + retrieval * 0.2 + research_completeness *0.25 + citation_correctness *0.2 + final_answer_quality * 0.15