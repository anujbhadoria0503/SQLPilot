# SQLPilot

SQLPilot is a local, multi-service assistant that routes a user's question to either a structured-data workflow or an uploaded-document question-answering workflow. The repository contains a Streamlit interface, a LangGraph-based Master Agent, a Text-to-SQL service, and a document RAG service.

> **Documentation note:** This README describes the implementation currently present in this repository. It does not claim that the services are deployed publicly. The application is started locally using `run_all.sh`.

## Contents

- [What it does](#what-it-does)
- [System architecture](#system-architecture)
- [Main workflows](#main-workflows)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Requirements and configuration](#requirements-and-configuration)
- [Run locally](#run-locally)
- [API overview](#api-overview)
- [SQL validation rules](#sql-validation-rules)
- [Session and data storage](#session-and-data-storage)
- [Limitations and implementation notes](#limitations-and-implementation-notes)

## What it does

SQLPilot supports two kinds of user-provided data:

| Input | Current interface support | Processing service |
|---|---|---|
| CSV | Yes | Text-to-SQL |
| PDF | Yes | Document RAG |
| DOCX | Yes | Document RAG |
| XLSX / XLS | Not exposed by the current Streamlit uploader; accepted by the SQL API | Text-to-SQL |

After a file is uploaded, the user can ask natural-language questions through the chat interface.

- **Structured data:** the Master Agent delegates the question to the Text-to-SQL specialist. The specialist inspects the SQLite database schema, generates SQL, validates it, and executes it.
- **Documents:** the Master Agent delegates the question to the RAG API. The RAG service retrieves relevant chunks from the current session's documents and sends the retrieved context to the Groq-hosted language model.
- **Mixed questions:** the Master Agent instructions allow it to call both specialist tools when a question needs database and document information.

The Master Agent is instructed to decline general questions outside the database/document scope.

## System architecture

The application is split into four cooperating parts:

1. **Streamlit frontend** — creates chat sessions, uploads files, displays chat history and renders SQL results.
2. **Master Agent API** — receives chat questions and uses a LangGraph tool-calling workflow to select the SQL or RAG specialist.
3. **Text-to-SQL service** — a separate LangGraph workflow with schema, validation and execution tools.
4. **RAG service** — parses PDF/DOCX documents, creates embeddings, stores vectors in local Qdrant and retrieves session-scoped context.

See [docs/architecture.md](docs/architecture.md) for the detailed component diagram and storage boundaries.

### High-level architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Frontend]
    UI --> MA[Master Agent API :8000]
    MA --> MG[Master LangGraph]
    MG -->|call_sql_agent| SQL[Text-to-SQL API / Agent :8002]
    MG -->|call_rag_agent| RAG[RAG API :8001]
    SQL --> DB[(Session SQLite Database)]
    SQL --> V[Schema / SQL Validation / Execution]
    RAG --> P[PDF / DOCX Parser and Chunking]
    P --> E[Sentence Transformers Embeddings]
    E --> Q[(Local Qdrant Collection)]
    RAG --> C[(Configured MySQL Database)]
    RAG --> L[Groq Chat Completion]
    SQL --> MG
    RAG --> MG
    MG --> UI
```

## Main workflows

### Structured-data question

1. The user uploads a CSV through Streamlit. The frontend sends it to the Text-to-SQL service with the current `session_id`.
2. The service loads the tabular data into a session-specific SQLite database.
3. The user asks a question; the frontend sends it to the Master Agent.
4. The Master Agent selects `call_sql_agent`.
5. The SQL specialist calls `get_schema`, generates a query, calls `validate_sql`, and then calls `execute_sql` when validation succeeds.
6. The result and generated SQL are returned to the Master Agent and then to the frontend.

### Document question

1. The user uploads a PDF or DOCX through Streamlit. The frontend sends it to the RAG service with the current `session_id`.
2. The RAG service parses the document into paragraph/table chunks and creates embeddings with `BAAI/bge-large-en-v1.5`.
3. The vectors and metadata are stored in the local Qdrant collection named `documents`. Document and conversation records are also stored through the configured MySQL connection.
4. The Master Agent selects `call_rag_agent`, which forwards the question and session ID to the RAG API.
5. The RAG service embeds the question, retrieves up to five matching chunks (with exact identifier matching when an identifier is detected), and sends the retrieved context to Groq.
6. The answer is returned to the Master Agent and displayed in Streamlit.

More detail is available in [docs/workflow.md](docs/workflow.md).

## Technology stack

| Layer | Technologies used in the repository |
|---|---|
| Frontend | Streamlit, Pandas |
| API services | FastAPI, Uvicorn, Pydantic |
| Agent orchestration | LangChain, LangGraph, LangChain-Groq |
| LLM provider | Groq API |
| SQL/data loading | SQLite, SQLAlchemy, Pandas |
| Document retrieval | Qdrant Client, Sentence Transformers |
| Embedding model | `BAAI/bge-large-en-v1.5` |
| Document parsing | PyMuPDF, Tesseract OCR, Mammoth, BeautifulSoup |
| Conversation/document metadata | MySQL through SQLAlchemy |

## Repository structure

```text
SQLPilot/
├── master_agent/
│   ├── app/
│   │   ├── graph/          # Master LangGraph state, nodes and workflow
│   │   ├── services/       # LLM, session context, history and logging
│   │   ├── tools/          # SQL and RAG delegation tools
│   │   └── main.py         # Master Agent FastAPI application
│   ├── frontend/
│   │   └── app.py          # Streamlit interface
│   └── requirements.txt
├── text-to-sql/
│   ├── app/
│   │   ├── database/       # Session SQLite connection and data loading
│   │   ├── graph/          # SQL LangGraph workflow
│   │   ├── services/       # File loading, LLM and logging
│   │   ├── tools/          # Schema, validation and execution tools
│   │   └── main.py         # Text-to-SQL FastAPI application
│   └── data/
│       └── sales.csv
├── rag-chatbot/
│   └── backend/
│       ├── app/
│       │   ├── api/routes/ # Upload, conversation and history endpoints
│       │   ├── db/         # MySQL models and connection
│       │   ├── prompts/    # RAG prompt
│       │   └── services/   # Parsing, chunking, embeddings and Qdrant
│       ├── main.py
│       └── requirements.txt
├── docs/
│   ├── architecture.md
│   └── workflow.md
└── run_all.sh
```

## Requirements and configuration

- Python 3.10+ is recommended for the type syntax used in the source.
- A Groq API key.
- A reachable MySQL database for the RAG service's conversation and document metadata.
- Tesseract OCR installed on the machine for image-based/scanned PDF pages.
- The Python packages imported by each service. The repository currently has requirements files for `master_agent` and `rag-chatbot/backend`; the Text-to-SQL folder does not currently contain its own requirements file. Some modules imported by the RAG parser and Master frontend are also not listed in their respective requirements files, so install the additional packages shown below.

### Environment variables

Create the following local environment files. Do not commit secrets.

**`master_agent/.env`**
```env
GROQ_API_KEY=your_groq_api_key
```

**`rag-chatbot/backend/.env`**
```env
GROQ_API_KEY=your_groq_api_key
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_HOST=your_mysql_host
DB_PORT=3306
DB_NAME=your_mysql_database
```

**Text-to-SQL environment:** `text-to-sql/app/services/llm_service.py` currently loads the dotenv file from the absolute path `/Users/anujsarita/Documents/SQLPilot/text-to-sql/.env`. On this machine, place the file at that path with:

```env
GROQ_API_KEY=your_groq_api_key
```

If the repository is cloned to a different location, that absolute path in the existing source will need to be accounted for. This documentation does not modify the source code.

### Prepare the virtual environments

The existing `run_all.sh` expects these virtual-environment locations: `master_agent/.venv`, `rag-chatbot/.venv`, and `text-to-sql/.venv`.

Run from the repository root:

```bash
python3 -m venv master_agent/.venv
source master_agent/.venv/bin/activate
pip install -r master_agent/requirements.txt
pip install requests streamlit pandas
deactivate

python3 -m venv rag-chatbot/.venv
source rag-chatbot/.venv/bin/activate
pip install -r rag-chatbot/backend/requirements.txt
pip install mysql-connector-python pymupdf pytesseract pillow mammoth beautifulsoup4
deactivate

python3 -m venv text-to-sql/.venv
source text-to-sql/.venv/bin/activate
pip install fastapi uvicorn python-dotenv langchain langchain-core langgraph langchain-groq sqlalchemy pandas python-multipart openpyxl xlrd
deactivate
```

Install Tesseract OCR separately using the package manager for your operating system. Configure MySQL before starting the RAG service.

## Run locally

Once the three environments and configuration files are ready, run this from the repository root:

```bash
chmod +x run_all.sh
./run_all.sh
```

The script starts the services on localhost:

| Component | URL |
|---|---|
| Master Agent API | http://127.0.0.1:8000 |
| RAG API | http://127.0.0.1:8001 |
| Text-to-SQL API | http://127.0.0.1:8002 |
| Streamlit frontend | http://localhost:8501 |

FastAPI's interactive API documentation is available at `/docs` on each API port.

Stop the processes with `Ctrl+C` in the terminal running the script.

## API overview

### Master Agent — port 8000

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health message |
| GET | `/sessions` | List saved sessions |
| GET | `/history/{session_id}` | Read messages and uploaded-file metadata |
| POST | `/register-file` | Register uploaded-file metadata |
| POST | `/query` | Route a user question through the Master Agent |
| DELETE | `/sessions/{session_id}` | Delete session data across services |

The `POST /query` body contains `query` and `session_id`.

### RAG service — port 8001

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health message |
| POST | `/upload` | Upload and index a PDF or DOCX |
| POST | `/ask-conversation` | Retrieve document context and answer a question |
| GET | `/conversations` | List conversations |
| DELETE | `/conversations/{session_id}` | Delete RAG session data |
| DELETE | `/delete-session` | Session deletion endpoint used by Master Agent |

### Text-to-SQL service — port 8002

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health message |
| POST | `/upload` | Load CSV/XLSX/XLS data into the session database |
| POST | `/query` | Run the standalone Text-to-SQL graph |
| DELETE | `/delete-session` | Delete the session SQLite database |

The Streamlit application currently uploads CSV, PDF and DOCX files. Although the Text-to-SQL API also accepts XLSX and XLS, those extensions are not currently included in the frontend uploader.

## SQL validation rules

The SQL validator currently:

- Allows one statement per request.
- Allows `SELECT`, `INSERT`, `UPDATE` and `DELETE`.
- Blocks `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `ATTACH`, `DETACH`, `PRAGMA` and `VACUUM`.
- Requires a `WHERE` clause for `UPDATE` and `DELETE`.
- Uses SQLite `EXPLAIN` to check query validity before execution.
- The execution tool invokes validation again before executing the statement.

These are application-level checks, not a guarantee that every generated or destructive query is harmless. Use test data and review write queries before using the system with important data.

## Session and data storage

| Data | Storage location |
|---|---|
| Master Agent chat history | JSON files under `master_agent/runtime/sessions/{session_id}/` |
| Master Agent uploaded-file metadata | JSON files under the same session directory |
| SQL tabular data | SQLite `session.db` under `master_agent/runtime/sessions/{session_id}/` |
| RAG vectors | Local Qdrant data under `rag-chatbot/backend/qdrant_data` when run from the backend directory |
| RAG conversation/message/document records | Configured MySQL database |
| Uploaded PDF/DOCX files | `rag-chatbot/backend/uploads/sessions/{session_id}/` |

A new chat receives a new session ID. The session ID is passed to the SQL and RAG services so that their data can be scoped to that chat. The Master Agent's delete-session route requests deletion from the RAG and SQL services and then removes its local JSON session directory.

## Limitations and implementation notes

- The application is designed to run locally; the checked-in startup script binds the APIs to `127.0.0.1`.
- The Master Agent delegates RAG questions to an HTTP RAG service; the document retrieval path is implemented in that service rather than as a separate LangGraph graph.
- The RAG service requires the MySQL settings in its environment and a compatible MySQL schema/database.
- The Text-to-SQL LLM service currently references a machine-specific dotenv path.
- The repository does not currently include a Text-to-SQL `requirements.txt`.
- No claim is made here that the services have been deployed, load-tested or security-audited.

## Detailed documentation

- [Architecture](docs/architecture.md)
- [End-to-end workflows](docs/workflow.md)
- [Master Agent component](master_agent/README.md)
- [Text-to-SQL component](text-to-sql/README.md)
- [Document RAG component](rag-chatbot/README.md)
