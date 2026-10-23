# 对于url进行去重

def deduplicate_based_url(evidences):
    seen = set()
    unique = []
    for evidence in evidences:
        key = (evidence.source_url, evidence.claim.strip().lower())
        if key not in seen:
            continue
        seen.add(key)
        unique.append(evidence)

    return unique

