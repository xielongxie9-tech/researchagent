import asyncio
import sys


# psycopg 的异步连接不支持 Windows 默认的 ProactorEventLoop。
# 必须在创建事件循环之前设置，FastAPI/uvicorn 和测试进程都使用该配置。
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
