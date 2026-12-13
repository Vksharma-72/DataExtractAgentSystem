# DataAIAgent

**A production-minded multi-agent data assistant built with LangGraph, LangChain and OpenAI.**

DataAIAgent turns a single natural-language request into either a **safe, read-only SQL query** against PostgreSQL or a complete **extract → transform → load** pipeline — automatically deciding which path to take, validating every query before execution, and tracing every run end-to-end with LangSmith.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-1C3C3C)
![LangChain](https://img.shields.io/badge/LangChain-1.x-1C3C3C)
![OpenAI](https://img.shields.io/badge/LLM-OpenAI-412991)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![LangSmith](https://img.shields.io/badge/Observability-LangSmith-FF6B35)

---

## Highlights

- **Supervisor / router architecture** — a structured-output router agent classifies each request as `sql` or `etl` and dispatches it to the right specialist graph.
- **SQL safety gate** — an LLM judge inspects every generated query and blocks anything that could mutate the database (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, …) before execution.
- **Live schema grounding** — the SQL agent introspects `information_schema` (tables, columns, data types, sample rows) at query time, so prompts stay accurate as the schema evolves.
- **Tool-calling ETL agent** — extracts data from REST APIs, transforms it with LLM-generated Pandas code, and writes CSV / JSON / Parquet outputs.
- **End-to-end observability** — LangSmith tracing is configured once and inherited by every agent, capturing graph nodes, LLM calls and tool executions.
- **Fail-safe tracing** — if the LangSmith key is missing or still a placeholder, tracing disables itself cleanly and the agents keep working.
- **Typed state everywhere** — every graph uses Pydantic schemas for its state, with `Annotated[list, add]` reducers for message accumulation.

---

## Architecture

```mermaid
flowchart TD
    U([User request]) --> R{Router Agent<br/>structured output}

    R -->|sql| S1[Curate question]
    R -->|etl| E1[ETL planning LLM]

    S1 --> S2[Introspect DB schema<br/>+ build prompt]
    S2 --> S3[Generate SQL]
    S3 --> S4{Safety judge}
    S4 -->|safe| S5[Execute read-only query]
    S4 -->|unsafe| S6[Cancel + explain why]
    S5 --> S7[Summarise results]
    S7 --> OUT([Final answer])

    E1 -->|tool call| T[Tool node]
    T -->|observation| E1
    E1 -->|no tool calls| OUT

    S6 --> OUT
```

### Graph screenshots

| Data agent (router) | SQL analyst |
| --- | --- |
| ![Data agent graph](data_agent_graph.png) | ![SQL analyst graph](sql_analyst_graph.png) |

| ETL analyst |
| --- |
| ![ETL analyst graph](etl_analyst_graph.png) |

The images above are generated directly from the compiled LangGraph graphs, so they always reflect the real topology.

---

## How it works

### 1. Routing

`agents/data_agent.py` asks the router LLM for a structured response (`RouteSchema`) constrained to the literals `sql` and `etl`. The result is stored in the graph state and drives a conditional edge — no brittle keyword matching.

### 2. SQL Analyst (`agents/sql_analyst.py`)

A deterministic, auditable pipeline rather than a free-roaming agent:

1. **Curate** – normalise and clarify the user's question.
2. **Ground** – connect to PostgreSQL and build context from tables, columns, data types and five sample rows per table.
3. **Generate** – produce a single PostgreSQL query (limited to 10 rows unless the user asks otherwise).
4. **Judge** – a second LLM call returns a structured safety verdict plus reasoning.
5. **Execute or cancel** – safe queries run; unsafe ones short-circuit with a human-readable explanation.
6. **Summarise** – convert the raw result into a concise, non-technical answer.

### 3. ETL Analyst (`agents/etl_analyst.py`)

A LangGraph tool-calling loop with two tools:

| Tool | What it does |
| --- | --- |
| `extract_load_tool` | Fetches a REST API endpoint and writes the payload to `data/extract/` as CSV, JSON or Parquet. |
| `transform_load_tool` | Inspects a local file, asks the LLM for Pandas code, executes the transformation and saves the result to `data/transform/`. |

The loop continues until the model stops requesting tools, then returns a final answer.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) |
| LLM framework | [LangChain](https://github.com/langchain-ai/langchain) |
| Models | OpenAI chat models via `langchain-openai` |
| Validation | Pydantic v2 |
| Database | PostgreSQL + `psycopg2` |
| Data processing | Pandas, Requests |
| Observability | [LangSmith](https://smith.langchain.com) |
| Tooling | `uv` for dependency management |

---

## Project structure

```text
.
├── main.py                  # Demo entry point — invokes the data agent
├── feed_db.py               # Bootstraps the sample PostgreSQL schema + CSVs
├── agents/
│   ├── data_agent.py        # Router graph: SQL vs ETL
│   ├── sql_analyst.py       # Curate → ground → generate → judge → execute → answer
│   └── etl_analyst.py       # Tool-calling ETL agent
├── utils/
│   ├── llm_pick.py          # Shared ChatOpenAI factory (low / medium / high)
│   ├── langsmith_config.py  # LangSmith tracing configuration
│   ├── database.py          # Schema introspection + query execution
│   └── etl_tools.py         # Extract, transform and code-execution helpers
├── Models/
│   └── schema.py            # Pydantic graph state + structured-output schemas
├── data/                    # Sample CSVs and ETL output folders
├── *.png                    # Auto-generated graph diagrams
├── pyproject.toml
└── .env.example
```

---

## Getting started

### Prerequisites

- Python **3.12**
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- PostgreSQL running locally
- An OpenAI API key
- *(Optional)* A LangSmith API key

### 1. Clone and install

```bash
git clone <your-repo-url>
cd DataAIAgent
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI key used by all agents |
| `LANGSMITH_API_KEY` | LangSmith key (`lsv2_pt_...`) |
| `LANGSMITH_TRACING` | `true` to upload traces (default when a key is set) |
| `LANGSMITH_PROJECT` | LangSmith project name (default: `dataaiagent`) |
| `LANGSMITH_ENDPOINT` | `https://api.smith.langchain.com` (or the EU endpoint) |
| `host` / `port` / `user` / `password` / `database` | PostgreSQL connection |

### 3. Load the sample database

```bash
python feed_db.py
```

This creates the ride-hailing schema (`users`, `vehicles`, `rides`, `payments`, `ratings`) and loads the CSVs from `data/`.

### 4. Run

```bash
python main.py
```

Or invoke an agent directly:

```python
from agents.data_agent import data_agent
from langchain_core.messages import HumanMessage

result = data_agent.invoke(
    {
        "messages": [HumanMessage(content="What are the different payment methods in our database?")],
        "route_response": "",
    }
)
print(result["messages"][-1].content)
```

---

## Observability with LangSmith

Tracing is configured in `utils/langsmith_config.py` and activated from the shared LLM factory, so **every agent inherits it automatically** — no per-node instrumentation required.

1. Create a key at [smith.langchain.com](https://smith.langchain.com) → **Settings → API Keys**.
2. Add it to `.env`:

   ```dotenv
   LANGSMITH_TRACING=true
   LANGSMITH_API_KEY=lsv2_pt_your_key_here
   LANGSMITH_PROJECT=dataaiagent
   LANGSMITH_ENDPOINT=https://api.smith.langchain.com
   ```

Each run appears in LangSmith as `data-agent`, with child runs for every graph node, LLM call and tool invocation. The project and endpoint can be overridden without code changes, and missing keys degrade gracefully.

---

## Example requests

| Request | Route |
| --- | --- |
| "What are the different payment methods we have in our database?" | SQL |
| "Which driver completed the most rides last month?" | SQL |
| "Extract data from `https://pokeapi.co/api/v2/pokemon` and save it to `data/extract` as CSV." | ETL |
| "Clean the extracted Pokémon CSV, keep only name and base experience, and save it as Parquet." | ETL |

---

## Design decisions

- **Deterministic SQL pipeline over an open agent** — fixed stages make the flow auditable, testable and easy to reason about in production.
- **Dedicated safety pass** — SQL generation and validation run as separate prompts/roles, reducing the chance of an unsafe query slipping through.
- **Schema introspection at runtime** — avoids stale hard-coded schema docs and keeps generated SQL grounded.
- **One LLM factory** — model selection (low / medium / high) and tracing live in one place, so swapping providers is a single-file change.
- **Structured outputs** — router and judge return Pydantic models, eliminating parsing ambiguity.

---

## Known limitations / roadmap

- Sandbox the `exec` used for generated Pandas code (e.g. restricted namespace, container, or `RestrictedPython`).
- Add retries, timeout handling and typed errors around database and API calls.
- Persist graph state with a LangGraph checkpointer for resumable sessions.
- Add unit tests for routing, SQL-safety verdicts and ETL tools, plus a CI pipeline.
- Containerise the app and database with Docker Compose for one-command setup.
- Expose the data agent behind a FastAPI endpoint.

---

## License

Add your preferred license here (e.g. MIT) before publishing.
