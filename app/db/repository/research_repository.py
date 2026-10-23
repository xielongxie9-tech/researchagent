from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.db.models import ResearchRecord


# 定义操作数据库表research_records的类
class ResearchRepository:
    # add
    async def create(self, research_id : str, query : str, max_iterations = 3):
        async with AsyncSessionLocal() as session:
            record = ResearchRecord(research_id = research_id,
                                    query = query,
                                    max_iterations=max_iterations,
                                    status="PENDING")
            # 将record设置为待添加状态
            session.add(record)
            # 将record添加到数据库中
            await session.commit()
            # 从数据库中重新读取这条记录，将数据库自动添加的属性赋值给对象
            await session.refresh(record)
            return record

    # update_status
    async def update_status(self,
                            research_id : str,
                            status : str,
                            error : str | None = None,
                            error_code : str | None = None,
                            failed_node : str | None = None,
                            failed_tool : str | None = None,
                            retry_count : int = 0):
        async with AsyncSessionLocal() as session:
            # 通过select在数据库中获取指定research_id的记录
            result =  await session.execute(select (ResearchRecord).where(ResearchRecord.research_id == research_id))
            #获取result中查询获得的唯一结果如果没有直接返回none
            record = result.scalar_one_or_none()
            if record is None:
                return None
            # 修改record的值
            record.status = status
            record.error = error
            record.error_code = error_code
            record.failed_node = failed_node
            record.failed_tool = failed_tool
            record.retry_count = retry_count
            # 写入数据库
            await session.commit()
            record = await session.refresh(record)
            return record

    # save_answer
    async def save_answer(self, research_id: str, answer: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ResearchRecord).where(
                    ResearchRecord.research_id == research_id
                )
            )
            record = result.scalar_one_or_none()
            if record is None:
                return None
            record.answer = answer
            record.status = "COMPLETED"

            await session.commit()
            record = await session.refresh(record)
            return record

    # get_by_id
    async def get_by_id(self, research_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ResearchRecord).where(
                    ResearchRecord.research_id == research_id
                )
            )
            return result.scalar_one_or_none()

    async def list_recent(self, limit: int = 20, offset: int = 0):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ResearchRecord)
                .order_by(ResearchRecord.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
            return result.scalars().all()
