from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.config.setting import settings


def get_async_database_url(url: str) -> str:
    """
    将 PostgreSQL URL 转换为当前环境已安装的 psycopg3 异步驱动。

    项目原有配置可能使用 asyncpg，但 Conda 环境实际安装的是 psycopg。
    SQLAlchemy 的 psycopg 方言同时支持同步和异步连接。
    """
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
    return url


# 创建数据库的连接


# 创建数据库的引擎(数据库的连接池)
engine = create_async_engine(
    get_async_database_url(settings.database_url),
    echo=False, #表示不打印日志
    pool_pre_ping=True, #每次从连接池获取连接之前先ping一下确保连接没有断开
)

# 创建异步数据库的会话工厂
AsyncSessionLocal = async_sessionmaker(bind=engine,
                                       class_=AsyncSession, #使用异步会话类
                                       expire_on_commit=False) #提交之后不自动清除对象的状态，以免之后访问属性时重新查询

# 获取数据库会话函数
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session #通过yield将session交给调用方使用，yield的作用将函数暂停在某一个位置然后吐出一个值，当函数下次再执行时会直接从暂停的位置继续执行
