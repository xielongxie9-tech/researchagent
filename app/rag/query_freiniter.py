from app.config.model import llm


def refine_query(
        original_query: str,
        current_query: str,
        review_results: str,
        searched_queries: list[str]
) ->str:
    search_text = "\n".join(
        searched_query for searched_query in searched_queries
    )
    prompt_text = (
        f"""
        你是一名科研检索Query Refinement Agent。
        原始的研究问题：
        {original_query}
        当前的研究问题：
        {current_query}
        reviewer的结果：
        {review_results}
        已经检索过的问题：
        {search_text}
        请生成一个新的更具体的query。
        
        要求：
        1. 必须围绕原始的研究问题；
        2. 优先解决reviewer指出的消息的缺口；
        3. 不要生成已经检索过的query;
        4. query应该更具体更简洁;
        5. 只输出新的搜索query。
        """
    )
    response = llm.invoke(prompt_text)
    refined_query = response.content.strip()
    normalized_query = refined_query.lower()
    for query in searched_queries:
        if normalized_query == query or normalized_query == query.strip().lower():
            return ""
    return normalized_query