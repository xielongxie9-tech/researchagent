from evaluation.datasets.models import Evidence
from app.db.models import ResearchEvidence
from app.db.models import ResearchCitation

def evidence_to_model(research_id: str, evidence: Evidence) -> ResearchEvidence:
    return ResearchEvidence(
        research_id=research_id,
        evidence_id=evidence.id,
        title=evidence.title,
        content=evidence.content,
        source=evidence.source,
        url=evidence.url,
        retrieval_score=evidence.retrieval_score,
        created_at=evidence.created_at,
    )




def citation_to_model(
    research_id: str,
    citation_index: int,
    claim: str,
    evidence_id: str | None,
    supported: bool,
    score: float,
    reason: str | None,
) -> ResearchCitation:

    return ResearchCitation(

        research_id=research_id,

        citation_index=citation_index,

        evidence_id=evidence_id,

        claim=claim,

        supported=supported,

        score=score,

        reason=reason,
    )