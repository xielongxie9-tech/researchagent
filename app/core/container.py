from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.config.setting import settings
from app.db.init_db import init_db



def sanitize_conn_string(url: str) -> str:
    """
        把 SQLAlchemy 风格的 URL（带 +asyncpg / +psycopg2 等驱动后缀）
        转换成 psycopg3 能识别的纯 postgresql:// URL。

        例: postgresql+asyncpg://user:pass@host/db → postgresql://user:pass@host/db
    """
    if url.startswith("postgres+"):
        return "postgresql://" + url.split("+",1)[1].split("://",1)[1]
    return url

class AppContainer():
    def __init__(self):
        self.checkpointer = None
        self._checkpointer_context = None

    async def start_up(self):
        raw_url = settings.checkpoint_db_url or settings.database_url
        checkpoint_url = sanitize_conn_string(raw_url)
        print("[container] initializing checkpoint store")
        try:
            self._checkpointer_context = (
                AsyncPostgresSaver.from_conn_string(checkpoint_url)
            )
            self.checkpointer = await self._checkpointer_context.__aenter__()
            await self.checkpointer.setup()
            await init_db()
            print("[container] checkpoint and database ready")
        except Exception:
            if self._checkpointer_context is not None:
                await self._checkpointer_context.__aexit__(None, None, None)
                self._checkpointer_context = None
                self.checkpointer = None
            raise

    async def shutdown(self):
        from app.tools.mcp_client import close_shared_researcher
        await close_shared_researcher()
        if self._checkpointer_context:
            await self._checkpointer_context.__aexit__(None, None, None)
            self.checkpointer = None

container = AppContainer()
