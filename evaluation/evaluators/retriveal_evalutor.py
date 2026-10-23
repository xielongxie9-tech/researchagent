# 对于milvus中数据搜索的结果进行评估
def evaluator_retrieval(
        retrieved_topics : list[str],
        relevant_topics : list[str],
):
    if not relevant_topics:
        return 1.0

    retrieved = set(retrieved_topics)
    relevant = set(relevant_topics)

    matched = relevant & retrieved

    return len(matched) / len(relevant)