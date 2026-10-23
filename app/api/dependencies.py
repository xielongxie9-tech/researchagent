from fastapi import Request

from app.core.container import container
from app.db.database import AsyncSessionLocal
from app.services.research_service import ResearchService


async def get_research_service(request: Request):
    service = ResearchService(
        checkpointer=request.app.state.container.checkpointer,
        session=AsyncSessionLocal(),
    )
    try:
        yield service
    finally:
        await service.close()


async def run_research_task(research_id: str):
    """每个后台任务使用独立会话，避免并发请求共享 SQLAlchemy Session。"""
    service = ResearchService(
        checkpointer=container.checkpointer,
        session=AsyncSessionLocal(),
    )
    try:
        await service.run_research(research_id)
    finally:
        await service.close()
