# 从问题到可追溯报告：用 LangGraph 和 FastAPI 构建 Research Agent

**中文版** | [English Version](#english-version)

大语言模型可以直接回答一个问题，但“生成一份能够核验来源的研究报告”是另一类工程问题。系统需要拆解问题、并发搜索、筛选证据、识别冲突、控制返工轮次，并让最终报告中的事实可以回溯到具体来源。Research Agent 用 LangGraph 编排多个职责明确的 Agent，用 FastAPI 暴露异步任务接口，再通过 PostgreSQL、Redis、Chroma 和 Milvus 分别处理任务状态、检查点、向量检索和长期记忆。

本文依据项目当前源码，说明这套系统如何工作、为什么这样拆分，以及部署为在线服务时需要注意什么。

## 1. 要解决的问题

单次 LLM 调用适合回答局部问题，却难以稳定完成完整研究流程。它通常缺少显式的研究计划、来源追踪和覆盖度检查，也可能在证据不足时继续生成看似确定的结论。

Research Agent 将研究过程建模为一个可中断、可路由的工作流：

1. Planner 把用户问题转化为研究目标和信息缺口。
2. Supervisor 将当前缺口拆成最多三个独立任务。
3. LangGraph 并行运行多个 Researcher 分支，收集网页和向量证据。
4. Synthesizer 去重、排序并综合证据，同时标记冲突。
5. Reviewer 检查覆盖度、来源质量和未解决冲突，决定继续研究还是写作。
6. Writer 只根据收集到的证据生成带 `[数字]` 引用的 Markdown 报告。

最终产物不是一段孤立的文本。系统还会保留研究证据、最终报告、节点耗时、工具调用和 token 使用量，便于在任务完成后定位问题。引用核验结果可以在评估流程中另行持久化。

## 2. 系统结构

```mermaid
flowchart TD
    A[FastAPI / POST /api/research] --> B[创建任务记录与状态]
    B --> C[后台执行 LangGraph]
    C --> D[Planner]
    D --> E[Supervisor]
    E -->|Send 并行分发| F1[Researcher 1]
    E -->|Send 并行分发| F2[Researcher 2]
    E -->|Send 并行分发| F3[Researcher 3]
    F1 --> G[Synthesizer]
    F2 --> G
    F3 --> G
    G --> H[Reviewer]
    H -->|证据不足| E
    H -->|审核通过或达到上限| I[Writer]
    I --> J[保存报告、证据与追踪]
    J --> K[GET /api/research/:id/result]
```

这个结构把“谁负责什么”落实为图中的节点，而不是依赖一段不断膨胀的提示词。每个节点只修改自己负责的状态字段，路由函数再根据这些字段决定下一步。

## 3. 用 ResearchState 管理协作

`ResearchState` 是多个 Agent 之间的数据协议。它包含用户问题、研究计划、研究任务、原始证据、综合证据、冲突、审核结论、最终报告和错误信息。

并行分支会遇到状态合并问题。LangGraph 默认不会替应用推断两个列表应该如何合并，因此状态中为并发写入的证据、消息、引用和检索指标声明了 reducer。例如证据列表使用 `operator.add`，使多个 Researcher 的结果可以在汇合节点中保留；单值字段则使用后写覆盖或取最大轮次的方式合并。

这项设计还解决了两个实际问题：

- `Send` 分发给 Researcher 的数据必须显式携带 `research_id`、原始问题和检索上下文，否则追踪和子任务执行会丢失关键信息。
- 每个并行分支必须返回状态更新，而不是返回一个尚未执行的新图对象。LangGraph 调度的是节点返回结果，不会自动执行节点内部创建的另一个图。

当工作流出错时，错误节点会保留失败节点、失败工具、错误码和重试次数，再以 `FAILED` 状态结束。这样 API 返回的不是笼统的“请求失败”，而是可用于排查的结构化错误。

## 4. 多 Agent 如何协作

### Planner：先确认要研究什么

Planner 接收用户问题，并尝试从 Milvus 中检索过去的研究记忆。长期记忆不可用时，系统记录警告并继续核心流程，因为记忆是增强能力，不应成为单点故障。

LLM 通过 Pydantic 结构化输出返回研究简介与研究缺口。结构化结果比自由文本更稳定：Supervisor 可以直接读取缺口主题、响应内容和优先级。

### Supervisor：按缺口生成任务

Supervisor 结合研究简介、历史反馈和当前轮次生成任务，提示词要求优先处理高优先级缺口、避免重复已充分研究的内容，并限制每轮最多三个任务。

任务生成后，`distribute_task` 使用 LangGraph 的 `Send` 并行分发 Researcher。相比串行搜索，这种方式缩短了多个独立子问题的总执行时间。

### Researcher：在预算内选择工具

每个 Researcher 分支先进行向量候选检索，再进入 LLM 工具循环。循环同时受以下预算约束：

- 单次研究最多执行的 Agent 轮次；
- 最大工具调用数量；
- 单次任务的研究 token 上限；
- 工具输出最大字符数；
- 总检索轮次与最低相关度。

工具调用由 MCP 执行器统一处理，并支持超时与异常包装。Web 搜索工具返回候选结果后，Researcher 将内容转换为 `Evidence`，按证据 ID 去重，再提炼为可供综合步骤使用的研究结果。

这里的关键不是让模型无限调用工具，而是让模型在已有证据足够时停止。`max_iterations` 控制的是研究返工上限，不是要求每个问题固定跑满所有轮次。

### Synthesizer：从结果中建立证据集合

Synthesizer 接收 Researcher 的结构化结果，先按 URL 去重，再参考来源类型优先级排序。提示词要求它保留支持性证据、合并重复结论、识别事实冲突，并为综合证据评估置信度。

综合结果区分“证据”和“冲突”。只有真正的矛盾才进入冲突列表；如果差异来自实验环境、数据版本或评价指标，系统应说明条件，而不是错误地标记为事实冲突。

### Reviewer：决定继续研究还是结束

Reviewer 检查证据是否覆盖研究目标、是否存在低质量来源支撑的关键结论、是否有未解决冲突。它返回布尔审核结果和下一轮建议。

路由规则决定下一步：

- 审核通过时进入 Writer。
- 未通过且未达到轮次上限时回到 Supervisor。
- 未通过但已达到上限时进入 Writer，避免无限循环。

最终报告仍可能带有尚未完全解决的限制。轮次上限是成本控制机制，不是事实正确性的保证。

### Writer：把证据组织成报告

Writer 收到的不是另一轮自由搜索的结果，而是研究简介、结构化证据和原始来源。提示词要求使用 Markdown、区分摘要与分析、重要事实添加 `[数字]` 引用，并禁止引入未提供的证据。

完整报告保存到 `research_records.answer`。调用结果接口时，最终文本位于 `answer` 字段。

## 5. 混合检索：同时利用本地向量与实时 Web

项目支持四种检索模式：

| 模式 | 行为 |
| --- | --- |
| `vector` | 只使用 Chroma 中的向量结果 |
| `web` | 只使用 Tavily 搜索结果 |
| `hybrid` | 并行获取两类结果并进行融合 |
| `hybrid_rerank` | 融合后增加 reranker 排序 |

在混合模式下，系统用 `asyncio.gather` 并行执行向量检索与 Web 检索，再通过带权 Reciprocal Rank Fusion 合并候选。两种来源的原始分数含义不同，不能直接相加，因此融合依据候选在各自列表中的排名，而不是直接比较 Tavily 分数与向量相似度。

去重键优先使用规范化 URL；本地文档没有 URL 时使用文档 ID，最后才使用标题与内容摘要。合并后的候选可以保留多个来源标记，并在内容长度不同时选择更完整的文本。

检索层还负责一个容易被忽略的工程细节：向量检索得到的 metadata 可能包含空值或非字符串字段。写入 Chroma 前需要规范化为受支持的标量类型，否则问题会在写入阶段才暴露，而不是在检索阶段。

## 6. FastAPI 如何承载长任务

创建一个研究任务只需要发送问题：

```powershell
$body = @{
    query = "What are the main trade-offs of hybrid retrieval?"
    max_iterations = 1
} | ConvertTo-Json

$created = Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8083/api/research" `
    -ContentType "application/json" `
    -Body $body

$researchId = $created.research_id
```

接口立即返回 `research_id` 和 `PENDING` 状态，并通过 FastAPI `BackgroundTasks` 启动图工作流。随后可以轮询状态：

```powershell
Invoke-RestMethod "http://127.0.0.1:8083/api/research/$researchId"
```

任务结束后获取报告：

```powershell
Invoke-RestMethod "http://127.0.0.1:8083/api/research/$researchId/result"
```

主要接口如下：

| 方法与路径 | 用途 |
| --- | --- |
| `POST /api/research` | 创建研究任务 |
| `GET /api/research` | 分页列出研究记录 |
| `GET /api/research/{id}` | 查询当前状态 |
| `GET /api/research/{id}/result` | 获取查询、状态、错误和最终报告 |
| `GET /api/research/{id}/evidences` | 获取持久化证据 |
| `GET /api/research/{id}/citations` | 获取引用记录 |
| `GET /api/research/{id}/traces` | 获取节点、工具和 LLM 追踪 |
| `POST /api/research/{id}/evaluation` | 保存评估结果 |
| `GET /api/health` | 检查服务状态 |

每个请求和后台任务创建独立的数据库会话。后台任务不能复用请求会话，否则并发任务可能触发 `Session is already flushing` 或会话处于非活动状态等错误。

## 7. 状态、检查点与数据存储

系统为不同数据选择了不同存储，而不是把所有状态塞进一张表：

- **PostgreSQL** 保存研究记录、最终报告、证据、引用核验记录和 Agent 追踪。
- **LangGraph PostgresSaver** 以 `research_id` 作为 `thread_id` 保存图检查点。
- **Redis** 缓存状态，过期时间为 24 小时；缓存缺失时状态接口回退到 PostgreSQL。
- **Chroma** 保存用于混合检索的向量内容。
- **Milvus** 保存跨任务的研究记忆：Planner 读取已有记忆，Writer 在报告完成后写入新的综合证据。

PostgreSQL 中有四类核心业务表：`research_records`、`agent_traces`、`research_evidences` 和 `research_citations`。普通研究流程自动保存研究记录、最终报告、原始证据和追踪；引用核验记录通过 `POST /api/research/{id}/evaluation` 写入。证据按 `research_id + evidence_id` 唯一，引用按 `research_id + citation_index` 唯一，避免重复写入破坏结果。

当完整任务失败时，服务会回滚主事务，再尝试保存已经收集到的部分证据。这样失败记录仍然能为排查提供上下文，同时不会把未完成结果标记为成功。

## 8. 追踪与可观测性

每个图节点由装饰器建立追踪上下文。Collector 记录四类对象：研究任务、图节点、LLM 调用和工具调用。每条 LLM 追踪包含节点名称、模型、开始时间、耗时、输入 token、输出 token、总 token 与错误。

任务执行结束后，Collector 将追踪记录写入 PostgreSQL，并产生汇总指标，例如 LLM 调用次数、工具调用次数、节点耗时和 token 总量。调用 `GET /api/research/{id}/traces` 可以查看持久化追踪。

这套追踪回答了一个具体问题：最终答案不好，问题出在规划、检索、综合、审核还是写作？如果只保存最终报告，这个问题通常只能靠日志猜测。

项目同时支持 LangSmith tracing，但内部追踪与 LangSmith 记录承担不同职责。前者是业务数据，可通过 API 查询；后者用于外部观测平台中的调用链分析。

## 9. 本地启动

项目使用 Conda 环境 `langgraph`。启动前需要准备 PostgreSQL、Redis、Milvus 和 Chroma，并设置 DeepSeek、DashScope、Tavily 等 API 密钥。

```powershell
conda activate langgraph
cd "E:\Program Files\pyproject\researchagent"
copy .env.example .env
python main.py
```

在 `.env` 中至少检查以下配置：

```dotenv
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/researchagent
CHECKPOINT_DB_URL=postgresql+psycopg://user:password@localhost:5432/researchagent
REDIS_URL=redis://localhost:6379/0
MILVUS_HOST=localhost
MILVUS_PORT=19530
VECTOR_DB_PATH=http://localhost:8000
DEEPSEEK_API_KEY=your_key
DASHSCOPE_API_KEY=your_key
TAVILY_API_KEY=your_key
```

不要直接保留示例文件中的占位值，也不要把真实密钥提交到版本库。示例 `VECTOR_DB_PATH` 中的主机名拼写需要改成有效的 Chroma 地址。

服务默认监听 `127.0.0.1:8083`，Swagger UI 位于 `http://127.0.0.1:8083/docs`。健康检查应返回：

```json
{"status":"ok","service":"research-agent"}
```

在 Windows 上直接运行 `python main.py`。入口会设置 `WindowsSelectorEventLoopPolicy`，以兼容项目使用的异步 PostgreSQL 驱动。绕过入口直接运行 `uvicorn app.main:app` 可能因事件循环策略不同而出现 psycopg 连接问题。

## 10. 工程实践与边界

这个项目最值得保留的设计，是把研究质量拆成可检查的中间产物，而不只依赖最终提示词：

- 结构化计划和审核结果降低了路由对自然语言解析的依赖。
- 原始证据、最终报告、执行追踪和可选的引用核验记录可以分别检查。
- 搜索、审核和写入都有明确的停止条件，成本不会无限增长。
- 并行图分支配合 reducer，保留并发结果并降低总延迟。
- 请求会话与后台任务会话分离，避免异步数据库会话的并发污染。
- 外部数据库和长期记忆失败时，系统区分核心能力与增强能力，尽量交付可验证结果。

当前实现仍有一些需要按部署场景处理的边界。FastAPI `BackgroundTasks` 在 Web 进程内执行，任务不会像消息队列一样在进程重启后自动恢复；生产环境可以替换为持久化队列。API 当前未加入认证和租户隔离，跨域配置也适合本地开发而不是直接公开到互联网。此外，轮次上限、token 上限和重试次数只能控制资源消耗，不能保证证据一定充分。

## 11. 结论

Research Agent 的核心不是“让多个 Agent 依次调用 LLM”，而是把研究工作流变成一个有类型状态、明确路由、可观测执行和可持久化证据的系统。LangGraph 负责协作与循环，混合检索负责扩大证据来源，Reviewer 负责质量控制，FastAPI 和数据库负责把一次研究变成可查询、可追踪的任务。

当系统把报告、证据、追踪以及可选的引用核验记录一起保存时，用户得到的就不只是一段答案。每一次结论都有机会回答三个更重要的问题：依据是什么，来源在哪里，失败发生在哪一步。

---

## English Version

[中文版](#从问题到可追溯报告用-langgraph-和-fastapi-构建-research-agent) | **English**

An LLM can answer a question in one response. Producing a research report whose claims can be checked against sources is a different engineering problem. The system must decompose the question, search concurrently, select evidence, identify conflicts, control revision loops, and keep final claims traceable to their sources. Research Agent uses LangGraph to coordinate specialized agents, FastAPI to expose an asynchronous task API, and PostgreSQL, Redis, Chroma, and Milvus for workflow state, checkpoints, vector search, and long-term memory.

This article describes the current implementation, explains why its major components are separated, and identifies the operational limits that matter when running it as a service.

## 1. The problem behind the architecture

A single LLM call is useful for a bounded question. It is less reliable for a complete research workflow because it has no explicit plan, source-tracking contract, or coverage check. It may also present a confident conclusion when the available evidence is thin.

Research Agent models research as an interruptible, routable workflow:

1. The Planner turns the user question into research objectives and information gaps.
2. The Supervisor converts the active gaps into up to three independent tasks.
3. LangGraph runs multiple Researcher branches in parallel to collect web and vector evidence.
4. The Synthesizer deduplicates, orders, and combines evidence while identifying conflicts.
5. The Reviewer checks coverage, source quality, and unresolved conflicts, then chooses another research pass or report writing.
6. The Writer produces a Markdown report with `[number]` citations, using only the collected evidence.

The final output is more than an isolated answer. The system also stores evidence, the final report, node durations, tool calls, and token usage so that an operator can diagnose how the result was produced. Citation verification can be persisted separately through the evaluation flow.

## 2. System shape

```mermaid
flowchart TD
    A[FastAPI POST /api/research] --> B[Create record and status]
    B --> C[Run LangGraph in background]
    C --> D[Planner]
    D --> E[Supervisor]
    E -->|Send fan-out| F1[Researcher 1]
    E -->|Send fan-out| F2[Researcher 2]
    E -->|Send fan-out| F3[Researcher 3]
    F1 --> G[Synthesizer]
    F2 --> G
    F3 --> G
    G --> H[Reviewer]
    H -->|Evidence gaps remain| E
    H -->|Pass or limit reached| I[Writer]
    I --> J[Persist report, evidence, and traces]
    J --> K[GET /api/research/:id/result]
```

The graph makes ownership explicit. Each node is responsible for a bounded part of the workflow, and routing functions determine the next step from the state those nodes return.

## 3. ResearchState as the collaboration contract

`ResearchState` is the data contract shared by the agents. It carries the user query, research plan, tasks, raw evidence, synthesized evidence, conflicts, review result, final report, and error details.

Parallel branches create a state-merge problem. LangGraph does not guess how concurrent list updates should be combined, so the state declares reducers for evidence, messages, citations, and retrieval metrics. The evidence list, for example, uses `operator.add` so results from multiple Researcher branches survive when the graph converges. Single-value fields use overwrite semantics or a maximum round value.

Two implementation details follow directly from that design:

- A task sent through `Send` must include `research_id`, the original query, and the retrieval context. Without them, tracing and downstream execution lose the information they need.
- A parallel branch must return a state update. It cannot return a new graph object that has not been executed; LangGraph schedules the result returned by the node.

When execution fails, the error node carries the failed node, tool, error code, and retry count into a `FAILED` terminal state. The API can then expose structured failure information instead of a generic request error.

## 4. How the agents divide the work

### Planner: define the research problem

The Planner receives the user query and attempts to retrieve related long-term memories from Milvus. If memory is unavailable, it logs the failure and continues. Memory improves reuse, but it is not allowed to become a single point of failure for the core workflow.

The LLM returns a Pydantic-validated research brief and a list of information gaps. Structured output gives the Supervisor fields it can route on directly instead of relying on brittle parsing of free-form prose.

### Supervisor: turn gaps into tasks

The Supervisor combines the research brief, previous feedback, and current iteration into a task plan. Its prompt prioritizes high-value gaps, avoids re-researching sufficiently covered material, and limits each round to three tasks.

`distribute_task` then uses LangGraph `Send` operations to fan out Researcher branches. Independent tasks can execute concurrently while preserving the shared state contract.

### Researcher: search within an explicit budget

Each Researcher branch first retrieves vector candidates, then enters an LLM tool loop. The loop is constrained by several budgets:

- maximum agent iterations;
- maximum tool calls;
- research token budget;
- maximum tool-output length;
- retrieval rounds and a minimum relevance score.

MCP handles tool execution and converts timeouts and exceptions into tool results. The web-search tool returns candidates that the Researcher converts into `Evidence`, deduplicates by evidence ID, and condenses into structured research results for the synthesis stage.

The design tries to stop when the collected evidence is sufficient, not to exhaust every available tool. `max_iterations` is a cap on review and rework, not a requirement to run every round.

### Synthesizer: build a defensible evidence set

The Synthesizer receives structured Researcher output, deduplicates by URL, and orders sources by priority. Its prompt requires it to retain supporting evidence, merge repeated claims, identify factual conflicts, and assign confidence to the synthesized evidence.

Evidence and conflicts remain separate outputs. A difference caused by experimental conditions, dataset versions, or evaluation metrics should be explained rather than automatically labeled as a factual conflict.

### Reviewer: choose revision or completion

The Reviewer checks whether the evidence covers the research brief, whether important claims rely on weak sources, and whether material conflicts remain unresolved. It returns a pass/fail decision and guidance for another round.

Routing follows three rules:

- Pass the review and continue to the Writer.
- Fail the review below the iteration cap and return to the Supervisor.
- Reach the cap and continue to the Writer to prevent an unbounded loop.

The cap controls cost; it does not guarantee that every factual question has been settled. A completed report can still contain stated limitations.

### Writer: turn evidence into a report

The Writer receives the research brief, structured evidence, and original sources. It is instructed to produce Markdown with an executive summary and analysis, add `[number]` citations to important claims, and avoid facts outside the supplied evidence.

The report is stored in `research_records.answer`. The result endpoint returns that value in the `answer` field.

## 5. Hybrid retrieval with local vectors and live web results

The project supports four retrieval modes:

| Mode | Behavior |
| --- | --- |
| `vector` | Use only vector results from Chroma |
| `web` | Use only Tavily search results |
| `hybrid` | Fetch both result sets and fuse them |
| `hybrid_rerank` | Fuse candidates and apply a reranker |

In hybrid mode, the system uses `asyncio.gather` to query vector and web sources concurrently. It then applies weighted Reciprocal Rank Fusion. Tavily scores and vector similarities do not share a scale, so the fusion step uses each candidate's rank in its source list instead of adding the raw scores directly.

Deduplication uses a normalized URL when available, a document ID for local content, and a content hash as a final fallback. When both sources identify the same item, the merged candidate records both retrieval sources and can retain the more complete text.

The retrieval layer also normalizes Chroma metadata before writing it. Vector metadata may arrive with nulls or unsupported types; validating it at the boundary prevents a failure from surfacing later during search.

## 6. Running long research jobs through FastAPI

Create a research task with a query:

```powershell
$body = @{
    query = "What are the main trade-offs of hybrid retrieval?"
    max_iterations = 1
} | ConvertTo-Json

$created = Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8083/api/research" `
    -ContentType "application/json" `
    -Body $body

$researchId = $created.research_id
```

The endpoint creates a record and returns `research_id` with `PENDING` status. FastAPI `BackgroundTasks` starts the graph workflow. You can then poll the status:

```powershell
Invoke-RestMethod "http://127.0.0.1:8083/api/research/$researchId"
```

Retrieve the final report after completion:

```powershell
Invoke-RestMethod "http://127.0.0.1:8083/api/research/$researchId/result"
```

The current API surface is:

| Method and path | Purpose |
| --- | --- |
| `POST /api/research` | Create a research task |
| `GET /api/research` | List research records with pagination |
| `GET /api/research/{id}` | Read the current status |
| `GET /api/research/{id}/result` | Read query, status, error, and final report |
| `GET /api/research/{id}/evidences` | Read persisted evidence |
| `GET /api/research/{id}/citations` | Read citation records |
| `GET /api/research/{id}/traces` | Read node, tool, and LLM traces |
| `POST /api/research/{id}/evaluation` | Persist an evaluation result |
| `GET /api/health` | Check service health |

Every request and background task uses its own database session. Reusing a request session for background work can produce concurrent-session errors such as `Session is already flushing` or a session in an inactive state.

## 7. State, checkpoints, and storage

The system uses different stores for different kinds of data:

- **PostgreSQL** stores research records, final reports, evidence, citation verification records, and agent traces.
- **LangGraph PostgresSaver** stores graph checkpoints with `research_id` as the `thread_id`.
- **Redis** caches status for 24 hours and falls back to PostgreSQL when the cache entry is absent.
- **Chroma** stores vector content used by hybrid retrieval.
- **Milvus** stores research memory: the Planner reads existing memory, and the Writer adds new synthesized evidence after a report is produced.

PostgreSQL has four core business tables: `research_records`, `agent_traces`, `research_evidences`, and `research_citations`. The normal research flow automatically saves records, final reports, raw evidence, and traces. Citation verification records are written through `POST /api/research/{id}/evaluation`. Evidence is unique by `research_id + evidence_id`, and citations are unique by `research_id + citation_index`, preventing duplicate writes from corrupting a result.

If a research run fails, the service rolls back the main transaction and attempts to persist evidence collected before the failure. The task remains failed, but the partial evidence remains available for diagnosis.

## 8. Trace data as a product feature

Each graph node runs inside a trace context. The Collector records four trace types: research runs, graph nodes, LLM calls, and tool calls. An LLM trace contains the node, model, timestamps, duration, input tokens, output tokens, total tokens, status, and error.

After execution, the Collector persists the traces to PostgreSQL and calculates aggregate metrics such as LLM call count, tool call count, node duration, and token usage. `GET /api/research/{id}/traces` exposes the persisted records.

The trace data answers a concrete operational question: if the report is weak, did the problem occur in planning, retrieval, synthesis, review, or writing? Storing only the final report usually leaves operators to answer that question from scattered logs.

LangSmith tracing is also supported. Internal traces are business records exposed through the API; LangSmith traces are better suited to inspecting calls across an external observability platform.

## 9. Run the project locally

The project uses the Conda environment `langgraph`. Before starting, make PostgreSQL, Redis, Milvus, and Chroma available, and configure the DeepSeek, DashScope, and Tavily credentials.

```powershell
conda activate langgraph
cd "E:\Program Files\pyproject\researchagent"
copy .env.example .env
python main.py
```

At minimum, check these values in `.env`:

```dotenv
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/researchagent
CHECKPOINT_DB_URL=postgresql+psycopg://user:password@localhost:5432/researchagent
REDIS_URL=redis://localhost:6379/0
MILVUS_HOST=localhost
MILVUS_PORT=19530
VECTOR_DB_PATH=http://localhost:8000
DEEPSEEK_API_KEY=your_key
DASHSCOPE_API_KEY=your_key
TAVILY_API_KEY=your_key
```

Replace placeholders with real local values and do not commit actual secrets. The example Chroma URL contains a hostname typo that must be corrected before use.

The API listens on `127.0.0.1:8083`, and Swagger UI is available at `http://127.0.0.1:8083/docs`. A healthy service returns:

```json
{"status":"ok","service":"research-agent"}
```

On Windows, start the application with `python main.py`. The entry point sets `WindowsSelectorEventLoopPolicy`, which is required for the project's asynchronous PostgreSQL driver. Starting `uvicorn app.main:app` directly can produce psycopg connection failures under a different event-loop policy.

## 10. Design lessons and operational limits

The strongest part of the design is that research quality is represented by inspectable intermediate artifacts rather than only a final prompt:

- Pydantic-validated plans and reviews reduce routing dependence on free-form text.
- Raw evidence, final reports, execution traces, and optional citation verification can be inspected separately.
- Search, review, and writing have stopping conditions, so cost does not grow without a bound.
- Parallel graph branches and reducers preserve concurrent results while reducing latency.
- Request and background-task database sessions are isolated to prevent async session conflicts.
- Optional memory and infrastructure failures are treated differently from failures in the core path.

The current implementation also has operational limits. FastAPI `BackgroundTasks` runs inside the web process, so a task does not resume automatically after a process restart as it would with a durable queue. A production deployment should replace or supplement it with persistent job execution. The API also has no authentication or tenant isolation, and its permissive CORS policy is intended for local development rather than direct public exposure. Iteration, token, and retry limits control cost; they do not prove that evidence is sufficient.

## 11. Conclusion

Research Agent is more than several agents calling an LLM in sequence. It turns research into a typed state machine with explicit routing, observable execution, and persisted evidence. LangGraph coordinates agent collaboration and loops, hybrid retrieval expands the evidence base, the Reviewer applies quality checks, and FastAPI plus PostgreSQL make a run queryable and traceable.

Because the system stores the report, evidence, traces, and optional citation verification, a user receives more than text. Every important conclusion can be examined through three practical questions: what supports it, where did that support come from, and at which step did the workflow succeed or fail?
