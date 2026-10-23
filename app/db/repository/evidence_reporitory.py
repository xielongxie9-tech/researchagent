from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ResearchEvidence


class EvidenceRepository:
    def __init__(self, session : AsyncSession):
        self.session = session


    async def create(self, evidence : ResearchEvidence) -> ResearchEvidence:
        self.session.add(evidence)
        await self.session.flush()

        return evidence

    async def list_by_research_id(self, research_id : str) -> ResearchEvidence:
        result = await self.session.execute(
            select(ResearchEvidence)
            .where(ResearchEvidence.research_id == research_id)
            .order_by(
                ResearchEvidence.retrieval_score.desc()
            )
        )
        return result.scalars().all()
