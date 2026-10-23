# 对证据进行去重
# 此处之后可以embedding之后再根据语义进行去重
def deduplication(evidences):
    # 保存去重判定的key
    seen = set()
    #保存独一无二的evidence
    unique = []
    for evidence in evidences:
        key = (
             evidence.claim,
            evidence.source_url
        )
        if key in seen:
            continue

        seen.add(key)
        unique.append(evidence)

    return unique