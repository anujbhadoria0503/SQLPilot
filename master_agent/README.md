# Master Agent and Streamlit Frontend

This folder contains SQLPilot's Streamlit interface and the Master Agent FastAPI service.

## Responsibilities

- Create and manage chat sessions.
- Accept user questions through the Streamlit UI.
- Route questions through a LangGraph tool-calling workflow.
- Delegate structured-data questions to the Text-to-SQL specialist.
- Delegate document questions to the RAG API.
- Store Master Agent chat history and uploaded-file metadata as JSON files under `runtime/sessions/{session_id}/`.
- Coordinate session deletion across the SQL and RAG services.

## Architecture

```mermaid
flowchart TD
    UI[Streamlit frontend] --> API[FastAPI app.main]
    API --> Graph[Master LangGraph]
    Graph --> Assistant[assistant node]
    Assistant --> Tools[ToolNode]
    Tools --> SQL[call_sql_agent<br/>subprocess]
    Tools --> RAG[call_rag_agent<br/>HTTP to :8001]
    SQL --> Graph
    RAG --> Graph
    Graph --> API
    API --> UI
```

The graph has an assistant node and a LangGraph ToolNode. The assistant chooses between the bound `call_sql_agent` and `call_rag_agent` tools. After a tool call, the graph returns to the assistant node.

## Local setup

The root `run_all.sh` expects a virtual environment at `master_agent/.venv`.

```bash
cd master_agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install requests streamlit pandas
```

Create `.env` in this directory:

```env
GROQ_API_KEY=your_groq_api_key
```

Start the API independently from the repository root with:

```bash
cd master_agent
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Start the UI in another terminal:

```bash
cd master_agent
source .venv/bin/activate
streamlit run frontend/app.py
```

The frontend expects the RAG and SQL services at ports 8001 and 8002 respectively. For the complete local stack, use `./run_all.sh` from the repository root.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health message |
| GET | `/sessions` | List chat sessions |
| GET | `/history/{session_id}` | Load messages and files |
| POST | `/register-file` | Store uploaded-file metadata |
| POST | `/query` | Invoke Master Agent |
| DELETE | `/sessions/{session_id}` | Delete session data across services |

## Session storage

Master Agent history and uploaded-file metadata are stored in:

```text
runtime/sessions/{session_id}/
├── history.json
└── files.json
```

The SQL delegation tool passes the active session ID to the SQL subprocess through `SQLPILOT_SESSION_ID`. The RAG delegation tool forwards the same session ID to the RAG API.

See the [root README](../README.md), [architecture](../docs/architecture.md) and [workflow](../docs/workflow.md) for the complete application design.
