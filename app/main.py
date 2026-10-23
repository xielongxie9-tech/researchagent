import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.research import router as research_router
from app.api.health import router as health_router
from app.core.container import container

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s"
        "%(levelname)s"
        "%(name)s"
        "%(message)s"
    ),
)
@asynccontextmanager
async def lifespan(app :FastAPI):
    await container.start_up()
    app.state.container = container
    try:
        yield
    finally:
        await container.shutdown()



app = FastAPI(
    lifespan=lifespan,
    title="Research Agent API",
    version="1.0.0",
    description=(
        "基于 LangGraph 的多 Agent 科研系统。"
        "通过 /api/research 创建任务，再按 research_id 查询状态和结果。"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": "Research Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/api/health",
        "research_api": "/api/research",
    }

app.include_router(
    research_router,
    prefix="/api/research",
    tags=["Research"],
)

app.include_router(
    health_router,
    prefix="/api/health",
    tags=["Health"],
)
