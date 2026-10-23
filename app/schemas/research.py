from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field



ResearchStatus = Literal[
    "PENDING",
    "RUNNING",
    "PLANNING",
    "PLANNER",
    "SUPERVISOR",
    "RESEARCHING",
    "SEARCHER",
    "SYNTHESIZING",
    "SYNTHESIZER",
    "REVIEWING",
    "REVIEWER",
    "WRITING",
    "WRITER",
    "COMPLETED",
    "FAILED",
]

class ResearchRequest(BaseModel):
    query : str = Field(..., min_length=2, max_length=2000, description="research question")

    max_iterations: int = Field(default=3, ge=1, le=5, description="maximum number of iterations")


class ResearchCreateResponse(BaseModel):
    research_id : str
    status : Literal["PENDING", "RUNNING"]

class ResearchStatusResponse(BaseModel):
    research_id : str

    status : ResearchStatus

    error : str|None = None

class ResearchResultResponse(BaseModel):
    research_id : str
    status : ResearchStatus
    query : str
    answer : str | None = None
    error: str | None = None


class ResearchListItem(BaseModel):
    research_id: str
    query: str
    status: ResearchStatus
    max_iterations: int
    created_at: datetime
    updated_at: datetime
