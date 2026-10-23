import logging
import time
from datetime import datetime

from langgraph.types import Checkpointer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import AsyncSessionLocal
from app.db.repository.research_repository import ResearchRepository
from app.graph.graph import create_graph
from app.services.redis_services import RedisService
from app.observabilty.context import set_research_id, reset_research_id, set_trace_collector, reset_trace_collector
from app.observabilty.collector import TraceCollector
from app.observabilty.logger import get_logger
from app.db.repository.citation_repository import CitationRepository
from app.db.repository.evidence_reporitory import EvidenceRepository
from app.db.repository.trace_repository import TraceRepository
from app.db import repository
from evaluation.persistence import evidence_to_model, citation_to_model
from app.observabilty.context import get_trace_collector
from app.observabilty.persistence import research_trace_to_model
from app.observabilty.trace import TraceResearch

logger = get_logger(__name__)


class ResearchService:
    def __init__(
            self,
            checkpointer: Checkpointer,
            session: AsyncSession | None = None,
    ) :
        self.session = session or AsyncSessionLocal()
        self.repository = (ResearchRepository())
        self.redis = RedisService()
        self.graph = create_graph().compile(checkpointer=checkpointer)
        self.trace_repository = TraceRepository(self.session)
        self.evidence_repository = EvidenceRepository(self.session)
        self.citation_repository = CitationRepository(self.session)

    async def close(self):
        await self.redis.close()
        await self.session.close()

    async def create_research(self, research_id : str, query : str, max_iterations : int = 3) :
        # 保存数据库
        await self.repository.create(research_id, query)
        await self.redis.set_status(research_id, "PENDING")
        # 修改redis相关的status
        await self.redis.set_status(research_id, "PENDING")
        logger.info(
            "research is created %s ", research_id
        )
        return {
            "research_id" : research_id,
            "status" : "PENDING",
        }

    async def get_status(self, research_id) :
        # 查看当前的记录是否为空
        record = await self.repository.get_by_id(research_id)
        if record is None:
            return None
        status = await self.redis.get_status(research_id)
        if not status:
            status = record.status
        return {
            "research_id" : research_id,
            "status" : status,
            "error" : record.error,
        }

    async def get_result(self, research_id: str):
        if research_id is None or research_id == "":
            return None

        record = await self.repository.get_by_id(research_id)

        if record is None:
            return None
        return {
            "research_id" : research_id,
            "status" : record.status,
            "query" : record.query,
            "answer" : record.answer,
            "error" : record.error,
        }

    async def list_research(
            self,
            limit: int = 20,
            offset: int = 0,
    ):
        records = await self.repository.list_recent(
            limit=limit,
            offset=offset,
        )
        return [
            {
                "research_id": record.research_id,
                "query": record.query,
                "status": record.status,
                "max_iterations": record.max_iterations,
                "created_at": record.created_at,
                "updated_at": record.updated_at,
            }
            for record in records
        ]
    async def update_status(self,research_id: str,
                            status: str,
                            error: str |None = None,
                            error_code: str |None = None,
                            failed_node :str |None = None,
                            failed_tool :str |None = None,
                            retry_count: int=0):
        await self.repository.update_status(research_id,
                                            status,
                                            error=error,
                                            error_code=error_code,
                                            failed_node=failed_node,
                                            failed_tool=failed_tool,
                                            retry_count=retry_count)
        await self.redis.set_status(research_id, status)

    async def run_research(self, research_id: str):
        record = await self.repository.get_by_id(research_id)
        if record is None:
            logger.error("research is not found %s", research_id)
            raise RuntimeError("research is not found")
        query = record.query
        max_iterations = record.max_iterations
        research_token = set_research_id(research_id)
        collector = TraceCollector()
        collector_token = set_trace_collector(collector)
        research_start_at = datetime.utcnow()
        research_start_time = time.perf_counter()
        status = ""
        error = None
        final_state = {}
        try:
            await self.update_status(research_id, "RUNNING")
            config = {
                "configurable" : {
                    "thread_id" : research_id,
                },
                "metadata" : {
                    "research_id" : research_id,
                },
                "tags" : ["research-agent"]
            }
            state_input = {
                "research_id" : research_id,
                "query" : query,
                "research_iterations" : 0,
                "max_iterations" : max_iterations,
                "evidences" : [],
                "citations" : [],
                "search_queries" : [],
                "retrieval_rounds" : 0,
                "max_retrieval_rounds" : 3,
                "status" : "RUNNING",
            }

            async for update in self.graph.astream(
                state_input,
                config=config,
                stream_mode="updates"
            ):
                for node_name, node_update in update.items():
                    final_state.update(node_update)
                    status = node_update.get("status")
                    if status:
                        await self.update_status(research_id,status,)
                    if final_state.get("status") == "FAILED":
                        await self.update_status(research_id, "FAILED",
                                                 error=final_state.get("error"),
                                                 error_code=final_state.get("error_code"),
                                                 failed_node=final_state.get("failed_node"),
                                                 failed_tool=final_state.get("failed_tool"),
                                                 retry_count=final_state.get("retry_count", 0))
                        logger.error(
                            "research is failed"
                            f"research_id : {research_id}"
                            f"tool_name:{final_state.get('failed_tool')}"
                            f"node_name:{final_state.get('failed_node')}"
                            f"error:{final_state.get('error')}"
                        )
                        return
                    logger.info("update research=%s node=%s", research_id, node_name)

            answer = final_state.get("final_report", "")
            if not answer :
                raise RuntimeError(
                    "research is finished"
                    "final_report is not find"
                )

            await self.repository.save_answer(research_id, answer)

            await self.redis.set_status(research_id, "COMPLETED")
            evidences = final_state.get("evidences", [])
            await self.persist_evidences(research_id, evidences)
            logger.info("research is finished %s", research_id)
            status = "SUCCESS"
        except Exception as e:
            logger.exception("research is failed %s", research_id)
            error = str(e)
            await self.session.rollback()
            try:
                await self.persist_evidences(
                    research_id,
                    final_state.get("evidences", []),
                )
            except Exception:
                logger.exception("failed to persist partial evidences")
            status="FAILED"
            await self.update_status(research_id, "FAILED", error=str(e))
        finally:
            finished_at = datetime.utcnow()
            research_trace = TraceResearch(
                research_id=research_id,
                started_at=research_start_at,
                duration_ms=(time.perf_counter() - research_start_time) * 1000,
                status=status,
                finished_at=finished_at,
                error=error,
            )
            research_trace_model = research_trace_to_model(research_trace)
            collector = get_trace_collector()
            if collector is not None:
                await collector.persist(self.trace_repository)
                await self.trace_repository.create_trace(trace=research_trace_model)
                metrics = collector.summarization_traces()
                logger.info(f"research metrics {metrics}")
            await self.session.commit()
            reset_research_id(research_token)
            reset_trace_collector(collector_token)

    async def get_traces(self,
                         research_id: str,):
        records = await self.trace_repository.list_by_research_id(research_id)
        return [
            {
                "id": record.id,
                "research_id":
                    record.research_id,

                "trace_type":
                    record.traces_type,

                "node_name":
                    record.node_name,

                "tool_name":
                    record.tool_name,

                "model_name":
                    record.model_name,

                "started_at":
                    record.started_at.isoformat(),

                "finished_at":
                    (
                        record.finished_at.isoformat()
                        if record.finished_at
                        else None
                    ),

                "duration_ms":
                    record.duration_ms,

                "input_tokens":
                    record.input_tokens,

                "output_tokens":
                    record.output_tokens,

                "total_tokens":
                    record.total_tokens,

                "retry_count":
                    record.retry_count,

                "status":
                    record.status,

                "error":
                    record.error,
            }
            for record in records
        ]
    async def persist_evidences(self, research_id: str, evidences):
        unique_evidences = {}
        for evidence in evidences:
            current = unique_evidences.get(evidence.id)
            if (
                    current is None
                    or evidence.retrieval_score > current.retrieval_score
            ):
                unique_evidences[evidence.id] = evidence

        for evidence in unique_evidences.values():
            model = evidence_to_model(research_id, evidence)
            await self.evidence_repository.create(model)

    async def get_evidences(self, research_id: str):
        records = await self.evidence_repository.list_by_research_id(
            research_id
        )
        return [
            {
                "evidence_id": record.evidence_id,
                "title": record.title,
                "content": record.content,
                "source": record.source,
                "url": record.url,
                "retrieval_score": record.retrieval_score,
                "created_at": record.created_at.isoformat(),
            }
            for record in records
        ]

    async def persist_citations(self, research_id: str, verification_results):
        for item in verification_results:
            model = citation_to_model(
                research_id = research_id,
                citation_index=item["citation_index"],
                claim=item["claim"],
                evidence_id=item["evidence_id"],
                supported=item["supported"],
                score=item["score"],
                reason=item["reason"],
            )
            await self.citation_repository.create(model)

    async def save_evaluation(
            self,
            research_id: str,
            evaluation: dict,
    ):

        verification_results = (
            evaluation.get(
                "verification_results",
                [],
            )
        )

        for item in verification_results:
            model = citation_to_model(

                research_id=
                research_id,

                citation_index=
                item[
                    "citation_index"
                ],

                claim=
                item[
                    "claim"
                ],

                evidence_id=
                item[
                    "evidence_id"
                ],

                supported=
                item[
                    "supported"
                ],

                score=
                item[
                    "score"
                ],

                reason=
                item.get(
                    "reason"
                ),
            )

            await self.citation_repository.create(
                model
            )

        await self.session.commit()

        return {
            "research_id":
                research_id,

            "saved_count":
                len(
                    verification_results
                ),
        }

    async def get_citations(
            self,
            research_id: str,
    ):

        records = await (
            self.citation_repository
            .list_by_research_id(
                research_id
            )
        )

        return [
            {
                "citation_index":
                    record.citation_index,

                "evidence_id":
                    record.evidence_id,

                "claim":
                    record.claim,

                "supported":
                    record.supported,

                "score":
                    record.score,

                "reason":
                    record.reason,
            }

            for record
            in records
        ]
