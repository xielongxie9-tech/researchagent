from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from app.api.dependencies import get_research_service, run_research_task
from app.schemas.research import (
    ResearchCreateResponse,
    ResearchListItem,
    ResearchRequest,
    ResearchResultResponse,
    ResearchStatusResponse,
)
from app.services.research_service import ResearchService
from app.utils.ids import create_research_id

router = APIRouter()


@router.get("", response_model=list[ResearchListItem])
async def list_research(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        service: ResearchService = Depends(get_research_service),
):
    return await service.list_research(limit=limit, offset=offset)


@router.post("", response_model=ResearchCreateResponse)
async def create_research(request: ResearchRequest,
                          background_tasks: BackgroundTasks,
                          service:ResearchService=Depends(get_research_service)):
    research_id = create_research_id()
    result = await service.create_research(
        research_id=research_id,
        query = request.query,
        max_iterations = request.max_iterations,
    )
    research_id = result["research_id"]
    background_tasks.add_task(run_research_task, research_id)
    return  result
# 注意必须将/{research_id}/result路由写在/{research_id}的前面不然会报错
@router.get("/{research_id}/result", response_model=ResearchResultResponse)
async def get_research_result(research_id: str,
                              service: ResearchService=Depends(get_research_service)):
    result = await service.get_result(research_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Research not found")
    return result

@router.get("/{research_id}", response_model=ResearchStatusResponse)
async def get_research_status(research_id: str,
                              service:ResearchService=Depends(get_research_service)):
    result = await service.get_status(research_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Research not found")
    return result


@router.get("/{research_id}/traces")
async def get_research_traces(research_id: str, service: ResearchService=Depends(get_research_service),):
    results = await service.get_traces(research_id)
    if results is None:
        raise HTTPException(status_code=404, detail="Research not found")
    return {
        "research_id": research_id,
        "traces" : results,
    }

@router.post("/{research_id}/evaluation")
async def save_evaluation(research_id: str, request: dict, service: ResearchService=Depends(get_research_service),):
    result = await service.save_evaluation(
        research_id=research_id,
        evaluation = request,

    )
    return result

@router.get(
    "/{research_id}/evidences"
)
async def get_research_evidences(
    research_id: str,
    service: ResearchService = Depends(
        get_research_service
    ),
):

    result = await service.get_evidences(
        research_id
    )

    return {
        "research_id":
            research_id,

        "evidences":
            result,
    }

@router.get(
    "/{research_id}/citations"
)
async def get_research_citations(
    research_id: str,
    service: ResearchService = Depends(
        get_research_service
    ),
):

    result = await service.get_citations(
        research_id
    )

    return {
        "research_id":
            research_id,

        "citations":
            result,
    }
