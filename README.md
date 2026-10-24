git# Research Agent

### Ask a question. Get a cited research report—not another tab graveyard.

**Research Agent** is an AI agent that searches the web, evaluates evidence, and turns scattered sources into a structured report through an autonomous **LLM workflow**.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)
![ChromaDB](https://img.shields.io/badge/Vector_DB-ChromaDB-FF6B6B)
![SentenceTransformers](https://img.shields.io/badge/Embeddings-SentenceTransformers-FFD21E)
![License](https://img.shields.io/badge/License-MIT-2ea44f)

## Demo / How it works

> 🎬 **Demo placeholder:** Add a 30–60 second GIF or video here showing a question, the agent’s research trail, and the final report.

1. **Plan** — an AI agent breaks your question into focused research tasks.
2. **Research** — specialist agents search the web and collect relevant sources.
3. **Retrieve** — SentenceTransformers embeddings and ChromaDB surface the strongest evidence.
4. **Verify** — a critic agent checks coverage, relevance, and unsupported claims.
5. **Write** — a reporter agent produces a clear, cited, structured report.

## Key Features

- 🧭 **Autonomous research planning** — decomposes broad questions into actionable sub-queries.
- 🔎 **Evidence-first web search** — gathers sources and keeps claims traceable with citations.
- 🧠 **RAG-powered memory** — uses a vector database to retrieve the most relevant context.
- 🤝 **Multi-agent orchestration** — coordinates specialized research, critique, and writing agents with LangGraph.
- 📄 **Structured reports** — generates executive summaries, findings, analysis, and source lists.
- 🧩 **Extensible workflow** — add search providers, models, tools, and output formats without rebuilding the pipeline.

## Quick Start

### Install

```bash
git clone https://github.com/YOUR_USERNAME/research-agent.git
cd research-agent
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env       # Windows: copy .env.example .env
```

Add your LLM and search-provider API keys to `.env`.

### Run in 3 steps

**1. Choose a research question.**

```text
What are the most promising applications of AI agents in healthcare?
```

**2. Launch the research automation.**

```bash
python -m research_agent "What are the most promising applications of AI agents in healthcare?"
```

**3. Review your report.**

```text
reports/ai-agents-in-healthcare.md
```

The report includes an executive summary, key findings, evidence-backed analysis, limitations, and sources.

## Architecture Overview

```text
Question
   │
   ▼
Planner ──► Research Agents ──► Web Sources
               │                    │
               │              Embed + index
               ▼                    ▼
           Critic Agent ◄──── ChromaDB retrieval
               │
               ▼
           Report Agent
               │
               ▼
     Structured, cited report
```

LangGraph coordinates the multi-agent flow, while **RAG** keeps each stage grounded in retrieved evidence. SentenceTransformers converts source chunks into embeddings; ChromaDB stores them for semantic search. The critic can request another research pass before the reporter synthesizes the final answer.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python |
| Agent orchestration | LangGraph |
| Vector database | ChromaDB |
| Embeddings | SentenceTransformers |
| Retrieval pattern | RAG |

## Roadmap

| Status | Plan |
| --- | --- |
| 🔜 | Source-quality scoring and conflict detection |
| 🔜 | Export to PDF, Markdown, Notion, and Google Docs |
| 🔜 | Local-model support for private research |
| 🔜 | Human-in-the-loop report editing |
| 💡 | Collaborative workspaces and scheduled research |

## Contributing & License

Contributions are welcome—from new search providers and agent tools to documentation and tests. Open an issue, fork the repository, create a focused branch, and submit a pull request.

Research Agent is released under the **MIT License**. See [LICENSE](LICENSE) for details.

## ⭐ Support the Project

If Research Agent saves you time, **star the repository** and share it with a developer who is still researching the hard way. Every star helps more people discover better, evidence-driven AI research.

[⭐ Star Research Agent](https://github.com/YOUR_USERNAME/research-agent)
