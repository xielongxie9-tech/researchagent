from datetime import datetime, timezone

from evaluation.datasets.models import Evidence


def test_evidence():
    evidence = Evidence(
        id="ev_rerank",
        title="Test",
        content="Test content",
        source="tavily",
        url="https://example.com",
        created_at=datetime.now(timezone.utc),
        retrieval_score=0.72,
        rerank_score=0.94,
        retrieval_source="hybrid",
    )
    assert(evidence.rerank_score == 0.94)
    assert(evidence.retrieval_source == "hybrid")