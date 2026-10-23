
import re

def extract_citations(final_answer: str):
    """
    从最终答案中提取[1],[2]等citation

    返回：
    [
    {
    "index" : 1,
    "claim" : "..."
    }
    ]
    """
    citations = []
    sentences = re.split(
        r"(?<=[。！？.!?])\s+|\n+",
        final_answer,
    )
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        matches = re.findall(
            r"\[(\d+)\]",
            sentence,
        )
        if not matches:
            continue
        claim = re.sub(
            r"\[(\d+)\]",
            sentence
        ).strip()
        for match in matches:
            citations.append({
                "index" : int(match),
                "claim" : claim,
            })
    return citations