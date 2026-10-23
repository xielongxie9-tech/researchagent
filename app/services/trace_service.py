from app.db.repository.trace_repository import TraceRepository
from app.db.models import AgentTrace


class TraceService:
    def __init__(self,
                 repository: TraceRepository):
        self.repository = repository

    async def record_node_trace(self, trace: AgentTrace):
        await self.repository.create_trace(
            research_id=trace.research_id,
            node_name=trace.node_name,
            trace_type="NODE",
            started_at=trace.started_at,
            finished_at=trace.finished_at,
            duration_ms=trace.duration_ms,
            status=trace.status,
            error=trace.error,
        )
