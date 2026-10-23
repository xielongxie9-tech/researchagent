

def map_citation_to_evidence(
        citations,
        evidences,
):
    """
    将Citation映射到Evidence上

    Writer中的1对于于evidences[0]
    Writer中的2对于于evidences[1]
    """
    mapped = []
    for citation in citations:
        index = citation["index"]
        evidence_position = index - 1
        if evidence_position < 0 or evidence_position >= len(evidences):
            mapped.append(
                {
                    **citation,
                    "evidence" : None,
                    "mapped_valid" : False
                }
            )
            continue
        mapped.append({
            **citation,
            "evidence" : evidences[evidence_position],
            "mapped_valid" : True
        })
    return mapped

def validate_citation_mapping(
        mapped_citations,
):
    """
    返回所有的citation是否都已经成功映射
    """
    if not mapped_citations:
        return False

    return all(
        mapped_citation["mapped_valid"]
        for mapped_citation in mapped_citations
    )