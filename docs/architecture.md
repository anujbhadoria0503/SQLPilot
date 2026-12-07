# SQLPilot — System Architecture

This document describes the architecture visible in the current source tree. It is intended as a technical map for developers and reviewers; it does not imply that the application is deployed or production-hardened.

## 1. Component view

```mermaid
flowchart TB
    User[User] --> Frontend[Streamlit UI<br/>master_agent/frontend/app.py]
    Frontend -->|HTTP :8000| MasterAPI[Master Agent FastAPI]
    MasterAPI --> MasterGraph[Master LangGraph<br/>assistant node + ToolNode]
    MasterGraph -->|call_sql_agent| SQLBridge[SQL delegation tool<br/>subprocess + session env]
    MasterGraph -->|call_rag_agent| RAGBridge[RAG delegation tool<br/>HTTP request]
    SQLBridge --> SQLAPI[Text-to-SQL LangGraph]
    SQLAPI --> SQLTools[Schema / Validate / Execute tools]
    SQLTools --> SQLite[(Session SQLite DB)]
    RAGBridge --> RAGAPI[RAG FastAPI :8001]
    RAGAPI --> Parser[PDF / DOCX parsing]
    Parser --> Chunks[Paragraph and table chunks]
    Chunks --> Embed[SentenceTransformer<br/>BAAI/bge-large-en-v1.5]
    Embed --> Qdrant[(Qdrant local collection: documents)]
    RAGAPI --> MySQL[(MySQL metadata and conversation records)]
    RAGAPI --> Groq[Groq chat completion]
    SQLAPI --> MasterGraph
    RAGAPI --> MasterGraph
    MasterGraph --> MasterAPI
    MasterAPI --> Frontend
```

## 2. Component responsibilities

### Streamlit frontend

Location: `master_agent/frontend/app.py`

- Creates a UUID-based chat session.
- Sends CSV uploads to the Text-to-SQL API and PDF/DOCX uploads to the RAG API.
- Registers uploaded-file metadata with the Master Agent.
- Loads session lists and message history from the Master Agent.
- Sends natural-language questions to `POST /query`.
- Displays SQL query text and structured SQL result rows when returned.
- Supports opening previous chats, starting a new chat and deleting a chat.

The current uploader exposes CSV, PDF and DOCX. XLSX/XLS are accepted by the SQL API but are not listed in the Streamlit uploader.

### Master Agent API and graph

Locations: `master_agent/app/main.py`, `master_agent/app/graph/`

The FastAPI application receives a question with a `session_id`, saves the user message, sets the session context and invokes `master_graph`.

The Master LangGraph consists of:
- `assistant`: invokes the Groq-backed chat model with the Master Agent system instructions and bound tools.
- `tools`: LangGraph `ToolNode` that executes the selected specialist tool.

The conditional edge routes to the tool node when the model requests a tool, then loops back to the assistant. If no tool is requested, the graph ends.

Available delegation tools:
- `call_sql_agent`: runs the SQL specialist graph in the Text-to-SQL virtual environment as a subprocess, passing `SQLPILOT_SESSION_ID`.
- `call_rag_agent`: sends the question and current session ID to the RAG API at `http://127.0.0.1:8001/ask-conversation`.

The Master Agent instructions restrict the assistant to database/SQL and uploaded-document questions. They allow both specialist tools to be used for a mixed question.

### Text-to-SQL service

Location: `text-to-sql/app/`

The FastAPI service accepts CSV/XLSX/XLS uploads and natural-language SQL questions. Uploaded tabular data is loaded into a SQLite database selected using `SQLPILOT_SESSION_ID`.

Its LangGraph has an assistant node and a tool node. The assistant is instructed to follow this sequence for database questions:

1. Call `get_schema` once.
2. Generate SQL using the returned tables and columns.
3. Call `validate_sql`.
4. Call `execute_sql` only after validation succeeds.
5. Return the SQL query and database result.

Tools:
- `get_schema` inspects the current SQLite database using SQLAlchemy.
- `validate_sql` checks statement count, allowed commands, blocked keywords, WHERE requirements for UPDATE/DELETE and SQLite syntax using `EXPLAIN`.
- `execute_sql` invokes validation again and then executes the SQL in a transaction. SELECT results are returned as columns and rows; write operations return affected-row information.

### Document RAG service

Location: `rag-chatbot/backend/app/`

The RAG FastAPI service has upload, conversation and history routes.

Document ingestion:
1. Accept PDF or DOCX and require a session ID.
2. Save the uploaded file under the session's upload directory.
3. Parse the document into paragraph/table sections and chunks.
4. Generate normalized embeddings using `BAAI/bge-large-en-v1.5`.
5. Upsert vectors and metadata into the local Qdrant collection `documents`.
6. Save document chunk records through the configured MySQL SQLAlchemy session.

Question answering:
1. Create an embedding for the user's question.
2. Search Qdrant with the session ID filter and optional filename filter; use exact identifier matching first when the question contains a matching identifier pattern.
3. Retrieve up to five chunks.
4. Build context from retrieved chunk text.
5. Send the question and context to the Groq chat completion model.
6. Return the answer, session ID and retrieved chunks.

PDF parsing uses PyMuPDF and falls back to Tesseract OCR when native page text is unavailable. DOCX parsing uses Mammoth and BeautifulSoup. The parser preserves paragraph/table type and available heading/page metadata.

## 3. Storage boundaries

```mermaid
flowchart LR
    Session[session_id]
    Session --> MasterFiles[Master Agent JSON<br/>history.json / files.json]
    Session --> SQLDB[SQLite<br/>session.db]
    Session --> RAGVectors[Qdrant payload<br/>session_id + filename + chunk metadata]
    Session --> RAGSQL[MySQL<br/>conversations / messages / documents]
    Session --> Uploads[Uploaded PDF/DOCX files]
```

| Store | Purpose | Current location |
|---|---|---|
| Master Agent JSON | Chat history and uploaded-file metadata | `master_agent/runtime/sessions/{session_id}/` |
| SQLite | Tabular data for Text-to-SQL | `master_agent/runtime/sessions/{session_id}/session.db` |
| Qdrant local | Document vectors and chunk payload | `rag-chatbot/backend/qdrant_data` when run from backend |
| MySQL | RAG conversation, message and document records | Connection values from `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` |
| Filesystem | Uploaded PDF/DOCX documents | `rag-chatbot/backend/uploads/sessions/{session_id}/` |

The Master Agent session deletion endpoint calls the RAG and SQL deletion endpoints and then removes the Master Agent's JSON session directory.

## 4. Local service topology

The repository's `run_all.sh` starts:

| Service | Bind address | Port |
|---|---|---:|
| Master Agent API | `127.0.0.1` | 8000 |
| RAG API | `127.0.0.1` | 8001 |
| Text-to-SQL API | `127.0.0.1` | 8002 |
| Streamlit | localhost | 8501 (default Streamlit port) |

## 5. Configuration boundaries

- Master Agent Groq key: `master_agent/.env`.
- RAG Groq key and MySQL connection settings: `rag-chatbot/backend/.env` when the backend is started from its directory.
- Text-to-SQL Groq key: the current source loads `/Users/anujsarita/Documents/SQLPilot/text-to-sql/.env` explicitly. This is machine-specific.
- The startup script expects virtual environments at `master_agent/.venv`, `rag-chatbot/.venv` and `text-to-sql/.venv`.

## 6. Important implementation caveats

- The RAG path is an API-backed retrieval service called by the Master Agent tool; it is not a separate LangGraph graph in the current repository.
- The RAG metadata connection is MySQL, while Text-to-SQL uses SQLite for uploaded structured data.
- The Streamlit uploader currently exposes CSV/PDF/DOCX only; the Text-to-SQL API additionally accepts XLSX/XLS.
- The current SQL validator is an application-level guard. It should not be treated as a complete SQL security boundary.
- The checked-in Text-to-SQL LLM dotenv path is absolute and should be considered when moving the project to another machine.
