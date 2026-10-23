import asyncio
import json
import socket
import sys
import urllib.request

import uvicorn


def is_research_agent_running(host: str, port: int) -> bool:
    try:
        with urllib.request.urlopen(
            f"http://{host}:{port}/api/health",
            timeout=1,
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return (
            payload.get("status") == "ok"
            and payload.get("service") == "research-agent"
        )
    except Exception:
        return False


def is_port_in_use(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


if __name__ == "__main__":
    host = "127.0.0.1"
    port = 8080

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    if is_research_agent_running(host, port):
        print(f"Research Agent is already running at http://{host}:{port}")
        print(f"Swagger UI: http://{host}:{port}/docs")
        raise SystemExit(0)

    if is_port_in_use(host, port):
        print(f"Port {port} is already used by another application.")
        print("Stop that application or change the API port in main.py.")
        raise SystemExit(1)

    # 8000 端口由项目使用的 Chroma HTTP 服务占用，API 默认使用 8080。
    config = uvicorn.Config(
        "app.main:app",
        host=host,
        port=port,
    )
    server = uvicorn.Server(config)
    asyncio.run(server.serve())
