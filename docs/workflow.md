# SQLPilot — End-to-End Workflows

## 1. Application startup

The checked-in `run_all.sh` starts three FastAPI processes and the Streamlit frontend.

```mermaid
flowchart TD
    Start([Run ./run_all.sh]) --> Master[Master Agent :8000]
    Start --> RAG[RAG API :8001]
    Start --> SQL[Text-to-SQL API :8002]
    Master --> Wait[Startup wait]
    RAG --> Wait
    SQL --> Wait
    Wait --> UI[Streamlit frontend :8501]
    UI --> Ready([Open browser and use SQLPilot])
```

Before running the script, create the virtual environments at the paths it expects and configure the Groq/MySQL environment values. See the root README.

## 2. New chat and file upload

The Streamlit frontend creates a UUID session ID when a new chat is started. That ID is reused for the uploaded file and subsequent questions in that chat.

```mermaid
flowchart TD
    A[User starts a new chat] --> B[Frontend creates session UUID]
    B --> C{Uploaded file type}
    C -->|CSV| D[POST Text-to-SQL /upload]
    C -->|PDF or DOCX| E[POST RAG /upload]
    D --> F[SQL service loads file into session SQLite]
    E --> G[Parser extracts sections and chunks]
    G --> H[Embedding model creates vectors]
    H --> I[Qdrant stores vectors and payload]
    H --> J[MySQL stores document chunk record]
    F --> K[Frontend registers file metadata with Master Agent]
    I --> K
    J --> K
    K --> L[File appears in current chat]
```

Current frontend file types: CSV, PDF and DOCX. The Text-to-SQL API accepts XLSX/XLS too, but the Streamlit file uploader does not currently offer those extensions.

## 3. Structured-data question

```mermaid
flowchart TD
    A[User asks a data question] --> B[Streamlit POST /query to Master Agent]
    B --> C[Master Agent sets session context]
    C --> D[Master LangGraph assistant]
    D --> E[call_sql_agent]
    E --> F[Subprocess starts SQL graph with SQLPILOT_SESSION_ID]
    F --> G[SQL Agent calls get_schema]
    G --> H[LLM generates SQL from schema]
    H --> I[validate_sql]
    I --> J{Validation successful?}
    J -->|No| K[Return validation error to agent]
    K --> H
    J -->|Yes| L[execute_sql]
    L --> M[Execute in session SQLite database]
    M --> N[Return SQL and execution result]
    N --> O[Master Agent parses SQL result]
    O --> P[Save assistant history]
    P --> Q[Streamlit renders answer, SQL and result table]
```

The SQL Agent instructions specify one schema lookup, validation before execution, and a final answer containing the SQL query and result. The execution tool also calls the validator before executing.

## 4. Uploaded-document question

```mermaid
flowchart TD
    A[User asks a document question] --> B[Streamlit POST /query to Master Agent]
    B --> C[Master LangGraph assistant]
    C --> D[call_rag_agent]
    D --> E[POST /ask-conversation with session_id]
    E --> F[Embed question]
    F --> G{Identifier pattern detected?}
    G -->|Yes| H[Try exact identifier search in session]
    G -->|No| I[Semantic Qdrant search]
    H -->|No exact match| I
    H -->|Match| J[Use matching chunks]
    I --> J
    J --> K[Build context from up to five chunks]
    K --> L[Groq chat completion]
    L --> M[Return answer and retrieved chunks]
    M --> N[Master Agent returns response]
    N --> O[Streamlit displays answer]
```

The RAG retrieval function applies a session ID filter and an optional filename filter. The RAG prompt receives the retrieved context; when no context is available, the LLM service supplies a no-relevant-information context message.

## 5. Mixed question

The Master Agent's system instructions allow both `call_sql_agent` and `call_rag_agent` for a question that requires structured database information and uploaded-document information. Each specialist operates against the current session ID. The Master Agent then combines specialist results into a single response.

## 6. Session history and deletion

- Master Agent history and uploaded-file metadata are stored as JSON under `master_agent/runtime/sessions/{session_id}/`.
- RAG conversation/message/document records are stored through the configured MySQL connection; vectors are stored in Qdrant and uploaded documents are stored on disk.
- SQL data is stored in a session-specific SQLite file under the Master Agent session directory.
- The Master Agent's `DELETE /sessions/{session_id}` route calls the RAG `/delete-session` endpoint and SQL `/delete-session` endpoint, then removes its own JSON session directory.

```mermaid
flowchart TD
    A[DELETE /sessions/{session_id}] --> B[Master Agent API]
    B --> C[DELETE RAG /delete-session]
    C --> D[Delete Qdrant vectors, MySQL rows and uploaded files]
    D --> E[DELETE SQL /delete-session]
    E --> F[Delete session.db]
    F --> G[Delete Master Agent JSON session folder]
    G --> H[Return deletion status]
```

## 7. API endpoints at a glance

| Service | Method | Endpoint | Purpose |
|---|---|---|---|
| Master | GET | `/` | Health message |
| Master | GET | `/sessions` | List sessions |
| Master | GET | `/history/{session_id}` | Session messages and files |
| Master | POST | `/register-file` | Register file metadata |
| Master | POST | `/query` | Route a chat question |
| Master | DELETE | `/sessions/{session_id}` | Delete a complete session |
| RAG | POST | `/upload` | Ingest PDF/DOCX |
| RAG | POST | `/ask-conversation` | Retrieve context and answer |
| RAG | GET | `/conversations` | List conversations |
| RAG | DELETE | `/conversations/{session_id}` | Delete RAG session |
| RAG | DELETE | `/delete-session` | Master Agent deletion hook |
| SQL | POST | `/upload` | Load CSV/XLSX/XLS |
| SQL | POST | `/query` | Standalone SQL graph |
| SQL | DELETE | `/delete-session` | Delete SQL session database |
