
import asyncio
import os
import pathlib

import sys
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from app.config.model import llm

# 创建Researcher类保存大模型
class Researcher:
    def __init__(
            self,
            model,
            mcp_client,
            mcp_session,
            session_context,
            tools_map,
    ):
        self.model = model
        self.mcp_client = mcp_client
        self.session = mcp_session
        self.session_context = session_context
        self.tools_map = tools_map
    #     调用大模型
    async def invoke(self, messages):
        return await self.model.ainvoke(messages)
    # 关闭session
    async def closed(self):
        await self.session_context.__aexit__(None, None, None)


_shared_researcher = None
_researcher_lock = asyncio.Lock()


# 调用工具创建researcher
async def create_researcher():
    ROOT_PATH = pathlib.Path(__file__).resolve().parents[2]
    SERVER_PATH = str(
        ROOT_PATH
        /"app"
        /"tools"
        /"search.py"
    )
    client = MultiServerMCPClient({
        "search_server": {
            "transport" : "stdio",
            "command" : sys.executable,
            "args" : [
                SERVER_PATH
            ],
            "cwd": str(ROOT_PATH),
            "env": {
                **os.environ,
                "PYTHONPATH": (
                    str(ROOT_PATH)
                    + os.pathsep
                    + os.environ.get("PYTHONPATH", "")
                ),
            },
        }
    })
    session_contex = client.session("search_server")
    mcp_session = await session_contex.__aenter__()
    try:
        tools = await load_mcp_tools(mcp_session)
        print(tools)
        researcher = llm.bind_tools(tools)
        return Researcher(
            model = researcher,
            mcp_client = client,
            mcp_session = mcp_session,
            session_context = session_contex,
            tools_map = {tool.name: tool for tool in tools},
        )
    except Exception as e:
        await session_contex.__aexit__(None, None, None)
        raise e

async def get_shared_researcher():
    global _shared_researcher
    if _shared_researcher is None:
        async with _researcher_lock:
            if _shared_researcher is None:
                _shared_researcher = await create_researcher()
    return _shared_researcher


async def close_shared_researcher():
    global _shared_researcher
    if _shared_researcher is not None:
        researcher = _shared_researcher
        _shared_researcher = None
        await researcher.closed()
