# Google ADK Lessons — with Groq

Nine Jupyter notebooks that teach Google's Agent Development Kit (ADK)
the way the official docs at https://adk.dev teach it — but with Groq
as the only model, so everything runs on your own machine.

Built from the adk.dev docs (quickstart, agents, tools, sessions,
callbacks, evaluation, deployment) and verified against
**google-adk 2.17.1**. Every notebook is plain English first, code
second, and each one runs on its own.

## The model

Every notebook uses one model:

```python
from google.adk.models.lite_llm import LiteLlm
model = LiteLlm(model="groq/openai/gpt-oss-120b")
```

The key comes from the `GROQ_API_KEY` environment variable only. It is
never written into any file.

> **Important — the old model is dead.** Groq decommissioned
> `llama-3.3-70b-versatile`; it now returns 404. Use
> `groq/openai/gpt-oss-120b` instead. The older repos
> (`deb888/adk-groq-analyst` and `deb888/langchain-langgraph-adk-tutorial`)
> still name `llama-3.3-70b-versatile` and will 404 until they are updated
> to `groq/openai/gpt-oss-120b`.

## The notebooks

| # | Notebook | What it teaches |
|---|---|---|
| 1 | `01-your-first-agent.ipynb` | What an ADK agent is; point it at Groq; run it with a Runner; read the event stream. |
| 2 | `02-function-tools.ipynb` | Plain Python functions as tools; `ToolContext` and session state; state key prefixes. |
| 3 | `03-multi-agent-teams.ipynb` | A root agent with sub-agents; delegation; `description` as the routing table. |
| 4 | `04-workflow-agents.ipynb` | `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `output_key` / `{key}`; the new ADK 2 graph `Workflow`. |
| 5 | `05-sessions-and-state.ipynb` | Sessions, session isolation, reading a session back, state prefixes across users. |
| 6 | `06-memory.ipynb` | Long-term memory: ingest sessions, `load_memory` search, `search_memory` direct. |
| 7 | `07-callbacks-and-guardrails.ipynb` | The six callback points; blocking a prompt and a tool call; counting turns after the fact. |
| 8 | `08-mcp-tools.ipynb` | `McpToolset` over stdio with a tiny local MCP server (`mcp_server.py`); remote servers. |
| 9 | `09-evaluate-and-deploy.ipynb` | Writing a `.test.json` eval, `adk eval`, deployment targets, A2A agent cards, `LoggingPlugin`. |

## How to run

```bash
cd adk-docs-lessons
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GROQ_API_KEY=...        # get one free at console.groq.com
jupyter notebook
```

Then open the notebooks in order. Cells marked
`# Needs GROQ_API_KEY` call the Groq model; the rest run offline.

A ready-made venv already exists here as `.venv` with everything
installed.

## What does NOT work with Groq-only local setup

These are real adk.dev features that need Google, and how each notebook
handles them:

- **Built-in tools (`google_search`, `code_execution`, `url_context`).**
  They only run on Gemini models. Lesson 2 says so plainly and shows the
  Groq way instead: write your own function tool.
- **Google Cloud deployment (Agent Runtime, Cloud Run, GKE).**
  Lesson 9 explains the targets and commands, but nothing deploys from
  here — that needs a Google Cloud project and credentials.
- **Cloud session/memory services** (`VertexAiSessionService`,
  `VertexAiMemoryBankService`). Lessons 5 and 6 use the in-memory
  services, which are free and local but lose data on restart. The Cloud
  versions are named in the lessons so you know what to swap in.
- **LLM-judged eval criteria.** `adk eval` runs the agent on Groq, and
  trajectory scoring works. Some response-quality criteria default to a
  Gemini judge; if one errors, that is why.
- **`StdioServerParameters` is deprecated** in favour of
  `StdioConnectionParams` in ADK 2.17 — lesson 8 still uses it because it
  works, and the warning says so.
- **The three workflow agents are deprecated in ADK 2** in favour of the
  graph `Workflow`. Lesson 4 teaches both: the three templates (they
  still run) and the `Workflow` replacement.
- **MCP 2.x rename.** The `mcp` package renamed `FastMCP` to
  `MCPServer`. Lesson 8 and `mcp_server.py` use the new name.

## Files

- `01-...-09-....ipynb` — the lessons. No outputs are stored in them;
  run them yourself.
- `mcp_server.py` — the tiny notes MCP server used by lesson 8.
- `requirements.txt` — `google-adk[extensions,db]`, `jupyter`,
  `nbformat`, `mcp>=2`. The `[extensions]` extra is what brings in
  LiteLLM (Groq support); `[db]` brings in the database session service.
- `build_notebooks.py` — the script that generated the notebooks.
  Re-run it with `.venv/bin/python build_notebooks.py` to regenerate.
- `.venv/` — ready-made virtual environment.

Docs: https://adk.dev
