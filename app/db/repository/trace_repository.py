from datetime import datetime

from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AgentTrace


# 对于trace_record表进行操作的类
# 注意日志表只需要创建即可，不需要进行操作
class TraceRepository:
    def __init__(self, session: AsyncSession):
        self.session =  session
    # 新增一条trace_record的记录
    async def create_trace(self,
                     *,
                     trace: AgentTrace,
                           ):
        self.session.add(trace)

        await self.session.flush()
        return trace

    async def list_by_research_id(self, research_id : str):
        result = await self.session.execute(
            select(AgentTrace)
            .where(AgentTrace.research_id == research_id)
            .order_by(AgentTrace.started_at)
        )
        return result.scalars().all()

    async def insert_traces(self, traces: list[AgentTrace]):
        data = [trace.model_dump() for trace in traces]
        await self.session.execute(insert(AgentTrace).values(data))
        await self.session.commit()
