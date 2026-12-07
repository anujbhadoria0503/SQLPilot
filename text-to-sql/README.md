# Text-to-SQL Service

This folder contains SQLPilot's structured-data service. It exposes a FastAPI API and a LangGraph-based SQL specialist that converts natural-language questions into SQL operations over a session-specific SQLite database.

## Capabilities visible in the current source

- Accept CSV, XLSX and XLS uploads through `POST /upload`.
- Load tabular data into a session-specific SQLite database.
- Inspect database tables and columns using SQLAlchemy.
- Generate SQL using the schema returned by the schema tool.
- Validate a query before execution.
- Execute supported SQL and return rows or affected-row counts.
- Delete the SQLite database associated with a session.

## SQL Agent workflow

```mermaid
flowchart TD
    User[User question] --> Agent[LangGraph SQL assistant]
    Agent --> Schema[get_schema]
    Schema --> LLM[Generate SQL from schema]
    LLM --> Validate[validate_sql]
    Validate --> Check{Valid?}
    Check -->|No| Agent
    Check -->|Yes| Execute[execute_sql]
    Execute --> Result[SQL query and database result]
```

The SQL Agent instructions require schema inspection before SQL generation, validation before execution and a final response containing the SQL query and result. The execution tool invokes validation again before running the statement.

## Validation rules

The current validator:
- Allows one SQL statement per request.
- Allows `SELECT`, `INSERT`, `UPDATE` and `DELETE`.
- Blocks `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `ATTACH`, `DETACH`, `PRAGMA` and `VACUUM`.
- Requires `WHERE` for `UPDATE` and `DELETE`.
- Uses SQLite `EXPLAIN` to check syntax/schema compatibility before execution.

These checks are not a substitute for reviewing destructive queries or using a restricted database account.

## Local setup

The root startup script expects this virtual environment at `text-to-sql/.venv`. There is currently no `requirements.txt` in this folder, so install the packages imported by this service:

```bash
cd text-to-sql
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn python-dotenv langchain langchain-core langgraph langchain-groq sqlalchemy pandas python-multipart openpyxl xlrd
```

The LLM service currently loads the dotenv file from the absolute path `/Users/anujsarita/Documents/SQLPilot/text-to-sql/.env`. Put the Groq key in that file on the configured machine:

```env
GROQ_API_KEY=your_groq_api_key
```

If the repository is located elsewhere, account for the absolute dotenv path in the existing source before running on that machine. No source code has been changed as part of this documentation.

## Run independently

From the `text-to-sql` directory with its virtual environment activated:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

The API is available at `http://127.0.0.1:8002`; interactive docs are at `http://127.0.0.1:8002/docs`.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health message |
| POST | `/upload` | Upload CSV/XLSX/XLS with a session ID |
| POST | `/query` | Invoke the standalone SQL graph |
| DELETE | `/delete-session` | Delete the session SQLite database |

When called by the Master Agent, the SQL specialist is invoked as a subprocess and receives `SQLPILOT_SESSION_ID` in its environment. Session databases are stored under `master_agent/runtime/sessions/{session_id}/session.db`.

See the [root README](../README.md) and [architecture](../docs/architecture.md).
