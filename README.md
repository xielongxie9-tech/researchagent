# Research Agent

基于 **FastAPI + LangGraph + LangChain** 的多 Agent 科研系统。项目将研究任务拆分为规划、监督、并行检索、证据整合、质量复核和报告写作等阶段，并通过 MCP 调用 Tavily Web Search。

系统提供异步研究和 REST API：

- 提交研究问题后立即返回 `research_id`
- 使用 `research_id` 查询执行状态
- 研究完成后获取最终 Markdown 报告
- 查询证据、引用和执行 Trace
- 使用 PostgreSQL 保存研究记录和 LangGraph checkpoint
- 使用 Chroma 和 Milvus 提供向量检索及长期记忆

## 主要功能

- **多 Agent 协作**：Planner、Supervisor、Researcher、Synthesizer、Reviewer、Writer。
- **并行研究**：Supervisor 使用 LangGraph `Send` 将研究任务拆分为多个并行分支。
- **混合检索**：支持本地向量检索、Tavily Web Search、RRF 融合和可选 Reranker。
- **证据闭环**：证据采集、去重、排序、引用和最终报告生成。
- **长期记忆**：优先使用远程 Milvus；连接不可用时回退到 Milvus Lite。
- **异步 FastAPI**：耗时的研究任务在后台执行，不会阻塞创建任务接口。
- **并发隔离**：每个请求和后台任务使用独立 SQLAlchemy `AsyncSession`。
- **可观测性**：记录节点、工具和 LLM 调用耗时、Token 与错误信息。
- **OpenAPI 文档**：内置 Swagger UI 和 ReDoc。

## 系统架构

```mermaid
flowchart LR
    Client[Client / Swagger] --> API[FastAPI]
    API --> Background[Background Research Task]
    Background --> Planner[Planner]
    Planner --> Supervisor[Supervisor]
    Supervisor --> R1[Researcher 1]
    Supervisor --> R2[Researcher 2]
    Supervisor --> R3[Researcher N]
    R1 --> Synthesizer
    R2 --> Synthesizer
    R3 --> Synthesizer
    Synthesizer --> Reviewer
    Reviewer -->|需要补充| Supervisor
    Reviewer -->|通过或达到上限| Writer
    Writer --> Report[Markdown Report]
    Report --> PostgreSQL[(PostgreSQL)]
    Background --> Checkpoint[(LangGraph Checkpoint)]
```

研究状态按以下方向变化：

```text
PENDING
  -> PLANNER
  -> SUPERVISOR
  -> SEARCHER
  -> SYNTHESIZER
  -> REVIEWER
  -> WRITER
  -> COMPLETED
```

任务失败时状态为 `FAILED`，错误原因记录在 `error` 字段。

## 技术栈

| 组件 | 用途 |
| --- | --- |
| FastAPI | REST API、Swagger 和依赖注入 |
| LangGraph | 多 Agent 状态图、并行分支和 checkpoint |
| LangChain / LangChain DeepSeek | LLM 调用和结构化输出 |
| MCP / FastMCP | Agent 工具服务 |
| Tavily | Web Search |
| PostgreSQL | 研究记录、证据、引用、Trace 和 checkpoint |
| Redis | 研究任务实时状态 |
| Chroma | 本地知识库向量检索 |
| Milvus | 长期研究记忆 |
| DashScope | Embedding |
| SQLAlchemy / psycopg | PostgreSQL 异步访问 |
| Uvicorn | ASGI 服务 |

## 项目结构

```text
researchagent/
├── main.py                       # Windows 兼容启动入口
├── requirements.txt              # Python 依赖
├── .env                          # 本地环境变量，不应提交
├── app/
│   ├── main.py                   # FastAPI 应用
│   ├── api/
│   │   ├── research.py           # 研究任务 API
│   │   ├── health.py             # 健康检查
│   │   └── dependencies.py       # 请求和后台任务依赖
│   ├── agents/                   # Planner/Researcher/Reviewer/Writer 等
│   ├── graph/                    # LangGraph 状态、节点和路由
│   ├── tools/                    # MCP 客户端、执行器和搜索工具
│   ├── rag/                      # Chroma、Hybrid Retrieval、Reranker
│   ├── memory/                   # Milvus 长期记忆
│   ├── db/                       # ORM、数据库初始化和仓储
│   ├── services/                 # Research、Redis 等业务服务
│   └── observabilty/             # Trace、Token 和日志
├── evaluation/                   # 检索、引用和 Agent 评估
└── tests/                        # 测试
```

## 环境要求

- Windows、Linux 或 macOS
- Python 3.13
- Conda
- Docker Desktop
- DeepSeek API Key
- Tavily API Key
- DashScope API Key

本项目当前使用的 Conda 环境：

```text
E:\conda3\envs\langgraph\python.exe
```

## 快速开始

### 1. 进入项目目录

```powershell
cd "E:\Program Files\pyproject\researchagent"
```

### 2. 激活 Conda 环境

```powershell
conda activate langgraph
```

查看解释器：

```powershell
python --version
where.exe python
```

预期 Python 解释器为：

```text
E:\conda3\envs\langgraph\python.exe
```

### 3. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

Milvus Lite 是可选回退存储。需要本地 Milvus Lite 时安装：

```powershell
python -m pip install milvus-lite
```

### 4. 配置环境变量

在项目根目录创建 `.env`：

```powershell
Copy-Item .env.example .env
```

至少需要配置：

```dotenv
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/DATABASE
REDIS_URL=redis://localhost:6379/0

MILVUS_HOST=localhost
MILVUS_PORT=19530
MILVUS_LITE_PATH=data/milvus_research_memory.db

DEEPSEEK_API_KEY=YOUR_DEEPSEEK_API_KEY
DEEPSEEK_BASE_URL=https://api.deepseek.com
TAVILY_API_KEY=YOUR_TAVILY_API_KEY
DASHSCOPE_API_KEY=YOUR_DASHSCOPE_API_KEY
```

可选配置：

```dotenv
APP_NAME=Research Agent
APP_VERSION=1.0.0
DEBUG=true

LANGSMITH_API_KEY=YOUR_LANGSMITH_API_KEY
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=research-agent

EMBEDDING_MODEL_NAME=YOUR_EMBEDDING_MODEL
RERANK_ENABLE=true
RERANK_MODEL_NAME=YOUR_RERANK_MODEL

MAX_RESEARCH_ROUNDS=4
RESEARCH_MAX_TOKEN=12000
RETRIEVAL_TOP_K=3
RETRIEVAL_MAX_ROUNDS=3
RETRIEVAL_MIN_SCORE=0.75
RETRIEVAL_MODE=hybrid_rerank
TAVILY_MAX_RESULTS=5
```

> 不要将 `.env` 提交到版本控制系统。

## 外部服务

项目运行依赖以下服务：

| 服务 | 默认地址 | 用途 |
| --- | --- | --- |
| PostgreSQL | `localhost:5432` | 业务数据和 checkpoint |
| Redis | `localhost:6379` | 实时任务状态 |
| Chroma | `localhost:8000` | 本地知识库 |
| Milvus | `localhost:19530` | 长期记忆 |
| etcd | Docker 内部 `2379` | Milvus 元数据 |
| SeaweedFS | Docker 内部 `8333` | Milvus 对象存储 |

当前 Docker 容器可通过以下命令启动：

```powershell
docker start `
  researchagent-postgres `
  researchagent-redis `
  researchagent-etcd `
  researchagent-seaweedfs `
  researchagent-milvus `
  chromadb
```

检查状态：

```powershell
docker ps --format "table {{.Names}}`t{{.Status}}`t{{.Ports}}"
```

如果 Milvus 暂时不可用，长期记忆会自动回退到：

```text
data/milvus_research_memory.db
```

核心研究流程仍可继续执行。

## 启动 API

在 Windows 上必须通过根目录的 `main.py` 启动：

```powershell
python main.py
```

不要直接使用：

```powershell
uvicorn app.main:app
```

因为 Windows 默认的 Proactor 事件循环与当前 psycopg 异步连接不兼容，可能导致 PostgreSQL 连接失败。

启动成功后：

| 页面 | 地址 |
| --- | --- |
| 根路径 | `http://127.0.0.1:8080/` |
| Swagger UI | `http://127.0.0.1:8080/docs` |
| ReDoc | `http://127.0.0.1:8080/redoc` |
| OpenAPI | `http://127.0.0.1:8080/openapi.json` |
| 健康检查 | `http://127.0.0.1:8080/api/health` |

健康检查返回：

```json
{
  "status": "ok",
  "service": "research-agent"
}
```

如果相同服务已在运行，启动入口会提示：

```text
Research Agent is already running at http://127.0.0.1:8080
```

## REST API

### 接口列表

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/` | 服务入口信息 |
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/research` | 查询研究历史 |
| `POST` | `/api/research` | 创建研究任务 |
| `GET` | `/api/research/{research_id}` | 查询任务状态 |
| `GET` | `/api/research/{research_id}/result` | 获取最终报告 |
| `GET` | `/api/research/{research_id}/evidences` | 获取证据 |
| `GET` | `/api/research/{research_id}/citations` | 获取引用 |
| `GET` | `/api/research/{research_id}/traces` | 获取执行 Trace |
| `POST` | `/api/research/{research_id}/evaluation` | 保存人工或外部评估 |

### 创建研究任务

```http
POST /api/research
Content-Type: application/json
```

请求体：

```json
{
  "query": "请分析 LangGraph 在复杂 Agent 工作流中的作用。",
  "max_iterations": 2
}
```

字段说明：

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `query` | string | 是 | 2-2000 个字符 |
| `max_iterations` | integer | 否 | 1-5，默认 3 |

PowerShell：

```powershell
$body = @{
    query = "请分析 LangGraph 在复杂 Agent 工作流中的作用。"
    max_iterations = 2
} | ConvertTo-Json

$created = Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8080/api/research" `
    -ContentType "application/json" `
    -Body $body

$researchId = $created.research_id
$researchId
```

返回：

```json
{
  "research_id": "research_xxxxxxxxxxxx",
  "status": "PENDING"
}
```

研究任务会在后台异步执行。`PENDING` 只表示任务已创建，不表示研究已经完成。

### 查询研究状态

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/research/$researchId"
```

返回：

```json
{
  "research_id": "research_xxxxxxxxxxxx",
  "status": "SEARCHER",
  "error": null
}
```

### 获取最终结果

当状态变为 `COMPLETED` 后：

```powershell
$result = Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/research/$researchId/result"

$result.answer
```

返回：

```json
{
  "research_id": "research_xxxxxxxxxxxx",
  "status": "COMPLETED",
  "query": "请分析 LangGraph 在复杂 Agent 工作流中的作用。",
  "answer": "# Markdown 最终研究报告\n\n...",
  "error": null
}
```

最终 Markdown 报告位于 `answer` 字段。

### 自动轮询结果

```powershell
while ($true) {
    $status = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8080/api/research/$researchId"

    Write-Host "当前状态: $($status.status)"

    if ($status.status -eq "COMPLETED") {
        $result = Invoke-RestMethod `
            -Uri "http://127.0.0.1:8080/api/research/$researchId/result"
        Write-Host $result.answer
        break
    }

    if ($status.status -eq "FAILED") {
        Write-Host "研究失败: $($status.error)"
        break
    }

    Start-Sleep -Seconds 3
}
```

### 查询研究历史

```http
GET /api/research?limit=20&offset=0
```

参数：

| 参数 | 默认值 | 范围 |
| --- | --- | --- |
| `limit` | 20 | 1-100 |
| `offset` | 0 | 大于等于 0 |

### 查询证据、引用和 Trace

```powershell
$evidences = Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/research/$researchId/evidences"

$citations = Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/research/$researchId/citations"

$traces = Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/research/$researchId/traces"
```

## 数据存储

PostgreSQL 中存储：

- 研究任务和最终答案
- 证据
- 引用及验证结果
- 节点、工具和 LLM Trace
- LangGraph checkpoint

Redis 中存储：

- `research:{research_id}` 实时状态

Chroma 中存储：

- 本地知识库文档和向量

Milvus 中存储：

- 研究报告产生的长期记忆

研究任务结束后，可以通过以下接口读取持久化结果：

```text
GET /api/research/{research_id}/result
GET /api/research/{research_id}/evidences
GET /api/research/{research_id}/citations
GET /api/research/{research_id}/traces
```

## 配置说明

### LLM 与检索

| 变量 | 说明 |
| --- | --- |
| `DEEPSEEK_API_KEY` | DeepSeek API Key |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 |
| `TAVILY_API_KEY` | Tavily Search API Key |
| `TAVILY_MAX_RESULTS` | Tavily 最大返回数量 |
| `DASHSCOPE_API_KEY` | DashScope Embedding Key |
| `EMBEDDING_MODEL_NAME` | Embedding 模型名称 |
| `RERANK_ENABLE` | 是否启用 Reranker |
| `RERANK_MODEL_NAME` | Reranker 模型名称 |
| `RETRIEVAL_MODE` | `vector`、`web`、`hybrid` 或 `hybrid_rerank` |

### Agent 控制

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MAX_RESEARCH_ROUNDS` | 4 | 单个 Researcher 最大内部轮数 |
| `RESEARCH_MAX_TOKEN` | 12000 | Researcher Token 上限 |
| `RETRIEVAL_TOP_K` | 3 | 本地向量检索数量 |
| `RETRIEVAL_MAX_ROUNDS` | 3 | 查询优化最大轮数 |
| `RETRIEVAL_MIN_SCORE` | 0.75 | 检索停止阈值 |
| `TOOL_TIMEOUT` | 10 | MCP 工具超时秒数 |
| `TOOL_MAX_RETRIES` | 3 | 工具重试次数 |

### 数据库与向量存储

| 变量 | 说明 |
| --- | --- |
| `DATABASE_URL` | PostgreSQL 异步连接地址 |
| `CHECKPOINT_DB_URL` | LangGraph checkpoint 地址，可选 |
| `REDIS_URL` | Redis 连接地址 |
| `MILVUS_HOST` | Milvus 主机 |
| `MILVUS_PORT` | Milvus 端口 |
| `MILVUS_LITE_PATH` | Milvus Lite 本地数据库路径 |

## Windows 兼容说明

当前项目使用 psycopg 异步连接。Windows 默认的 `ProactorEventLoop` 不受支持，因此：

1. 必须通过 `python main.py` 启动。
2. `app/__init__.py` 会设置 `WindowsSelectorEventLoopPolicy`。
3. `main.py` 使用 `asyncio.run(server.serve())`，避免 Uvicorn 默认选择 Proactor。

## 健康检查与验证

基础语法检查：

```powershell
python -m compileall -q app evaluation
```

依赖一致性：

```powershell
python -m pip check
```

API 健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8080/api/health
```

Swagger：

```text
http://127.0.0.1:8080/docs
```

## 常见问题

### `psycopg.errors.ConnectionTimeout`

PostgreSQL 未启动或地址配置错误：

```powershell
docker start researchagent-postgres
```

确认 `DATABASE_URL` 中的主机、端口、用户名、密码和数据库名称正确。

### `WinError 10048`

`8080` 已被占用。检查：

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen
```

如果 Research Agent 已在运行，启动入口会直接提示，不会重复启动。

### `Session is already flushing`

该错误由多个并发任务共用同一个 SQLAlchemy `AsyncSession` 导致。当前代码已经保证：

- 每个请求独立 Session
- 每个后台任务独立 Session

不要重新引入全局共享 Session。

### `HELLO` 或 Redis 认证错误

项目 Redis 客户端使用 RESP2。若使用旧版 Redis，不要启用 RESP3。

### MCP 工具提示 `No module named 'app'`

MCP 子进程需要项目根目录。当前 `mcp_client.py` 已自动设置：

- `cwd`
- `PYTHONPATH`

### Milvus 连接失败

确认 Milvus、etcd 和 SeaweedFS 正常运行：

```powershell
docker ps
```

Milvus 不可用时系统会尝试使用 Milvus Lite。长期记忆写入失败不会阻断最终报告。

### `使用的token已经超过限制`

Researcher 已达到 `RESEARCH_MAX_TOKEN`，会提前结束当前研究循环。它不是数据库错误；可以根据需要调大上限或减少 `max_iterations`。

## 安全说明

- 当前 API 默认监听 `127.0.0.1`，仅本机可访问。
- 当前 API 没有身份认证，不应直接暴露到公网。
- CORS 当前允许任意来源，生产环境应收紧 `allow_origins`。
- `.env`、API Key、数据库密码不得提交到版本控制系统。
- 删除 Docker 数据卷、Milvus 数据或 Chroma 数据目录会导致历史数据永久丢失。

## 当前限制

- 研究任务使用 FastAPI `BackgroundTasks`，适合单实例和本机部署。
- 多实例生产部署应将后台任务迁移到 Celery、RQ 或独立任务队列。
- 长时间研究依赖 LLM 与搜索 API 的网络稳定性。
- Token、工具和检索轮数配置需要根据实际成本调整。
