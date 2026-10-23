from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ResearchCitation


class CitationRepository:
    def __init__(self, session : AsyncSession):
        self.session = session

    async def create(self, citation : ResearchCitation) -> ResearchCitation:
        self.session.add(citation)

        await self.session.flush()
        return citation

    async def list_by_research_id(self, research_id: str):
        result = await self.session.execute(select(ResearchCitation).where(ResearchCitation.research_id==research_id)).order_by(
            ResearchCitation.citation_index.desc()
        )
        return result.scalars().all()
