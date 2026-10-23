def format_results(final_results: list):
    evidence_list = []
    for index, result in enumerate(final_results, start=0):
        evidence_list.append(f"""
        [{index}]
        claim : {result.claim},
        evidence : {result.evidence},
        source : {result.source_title},
        url : {result.source_url},
        confidence : {result.confidence},
        """)

    return "\n\n".join(evidence_list)
