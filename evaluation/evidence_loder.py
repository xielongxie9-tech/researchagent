from datetime import datetime

from evidence.models import Evidence


def load_evidence(data: list[dict]) -> list[Evidence]:
    evidences = []
    for item in data:
        evidences.append(
            Evidence(
                id=item["id"],
                title=item["title"],
                content=item["content"],
                source=item["source"],
                url=item["url"],
                created_at=datetime.fromisoformat(item["created_at"]),
                retrieval_score=float(item.get("retrieval_score", 0.0)),
            )
        )
    return evidences