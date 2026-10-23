import asyncio

from sqlalchemy import text

from app.db.database import engine
from app.db.models import Base

# Base为声明式基类，内部注册了所有继承它的所有模型类的表结构的信息
async def init_db():
    from app.db.models import ResearchRecord
    from app.db.models import AgentTrace
    from app.db.models import ResearchCitation

    async with engine.begin() as conn:
        await conn.run_sync(
            # 扫码所有继承Base的模型类，把他们的表结构的信息转换成CREATE TABLE的sql语句，注意表在创建的时候会自动使用is exists语句
            Base.metadata.create_all,
        )
        # create_all 不会修改已存在的表，补齐旧版本缺失的证据标题列。
        await conn.execute(text(
            "ALTER TABLE research_evidences "
            "ADD COLUMN IF NOT EXISTS title VARCHAR(1000)"
        ))

if __name__ == '__main__':
    asyncio.run(init_db())
