from fastapi import FastAPI, HTTPException
import requests
import re
import json
from pydantic import BaseModel
from .graph.workflow import master_graph
from .services.logger import get_logger
from .services.session_context import set_session_id, reset_session_id
from .services.history import (
    add_message,
    add_file,
    get_history,
    get_files,
    get_sessions,
    delete_session,
)
# Initialize Master Agent API
app = FastAPI(
    title="Master Agent API",
    version="1.0.0",
)
logger = get_logger(__name__)
RAG_HISTORY_URL = "http://127.0.0.1:8001/save-history"
RAG_DELETE_URL = "http://127.0.0.1:8001/delete-session"
SQL_DELETE_URL = "http://127.0.0.1:8002/delete-session"
# Save Master Agent conversation history
def save_master_history(
    session_id: str,
    role: str,
    content: str,
):
    try:
        response = requests.post(
            RAG_HISTORY_URL,
            json={
                "session_id": session_id,
                "role": role,
                "content": content,
            },
            timeout=10,
        )
        if response.status_code != 200:
            logger.warning(
                "Failed to save MySQL history: %s",
                response.text,
            )
    except Exception as e:
        logger.warning(
            "MySQL history service unavailable: %s",
            e,
        )
# Request model for Master Agent query
class QueryRequest(BaseModel):
    query: str
    session_id: str
# Request model for file registration
class RegisterFileRequest(BaseModel):
    session_id: str
    filename: str
    file_type: str
# Health check endpoint
@app.get("/")
def home():
    return {
        "message": "Master Agent API is running"
    }
# Get all chat sessions
@app.get("/sessions")
def sessions():
    return get_sessions()
# Get history and files for a session
@app.get("/history/{session_id}")
def history(session_id: str):
    return {
        "session_id": session_id,
        "messages": get_history(session_id),
        "files": get_files(session_id),
    }
# Register uploaded file metadata
@app.post("/register-file")
def register_file(request: RegisterFileRequest):
    if not request.session_id.strip():
        raise HTTPException(
            status_code=400,
            detail="session_id is required.",
        )
    if not request.filename.strip():
        raise HTTPException(
            status_code=400,
            detail="filename is required.",
        )
    add_file(
        request.session_id,
        request.filename,
        request.file_type,
    )
    return {
        "success": True,
        "session_id": request.session_id,
        "filename": request.filename,
        "file_type": request.file_type,
    }
# Permanently delete a complete session
@app.delete("/sessions/{session_id}")
def delete_session_endpoint(session_id: str):
    if not session_id.strip():
        raise HTTPException(
            status_code=400,
            detail="session_id is required.",
        )
    logger.info(
        "Permanent session deletion requested: %s",
        session_id,
    )
    rag_deleted = False
    sql_deleted = False
    try:
        # Delete RAG data:
        # Qdrant vectors, MySQL records and uploaded documents
        rag_response = requests.delete(
            RAG_DELETE_URL,
            params={
                "session_id": session_id,
            },
            timeout=60,
        )
        if rag_response.status_code != 200:
            logger.error(
                "RAG session deletion failed: %s",
                rag_response.text,
            )
            raise HTTPException(
                status_code=502,
                detail=(
                    "RAG session deletion failed: "
                    f"{rag_response.text}"
                ),
            )
        rag_deleted = True
        # Delete SQL session database
        sql_response = requests.delete(
            SQL_DELETE_URL,
            params={
                "session_id": session_id,
            },
            timeout=60,
        )
        if sql_response.status_code != 200:
            logger.error(
                "SQL session deletion failed: %s",
                sql_response.text,
            )
            raise HTTPException(
                status_code=502,
                detail=(
                    "SQL session deletion failed: "
                    f"{sql_response.text}"
                ),
            )
        sql_deleted = True
        # Delete Master Agent local history/files
        delete_session(session_id)
        logger.info(
            "Permanent session deletion completed: %s",
            session_id,
        )
        return {
            "success": True,
            "session_id": session_id,
            "rag_deleted": rag_deleted,
            "sql_deleted": sql_deleted,
            "master_deleted": True,
            "message": "Session permanently deleted.",
        }
    except HTTPException:
        raise
    except requests.exceptions.Timeout:
        logger.exception(
            "Session deletion timed out: %s",
            session_id,
        )
        raise HTTPException(
            status_code=504,
            detail="Session deletion request timed out.",
        )
    except requests.exceptions.ConnectionError:
        logger.exception(
            "Session deletion backend unavailable: %s",
            session_id,
        )
        raise HTTPException(
            status_code=502,
            detail="Required backend is not reachable.",
        )
    except Exception as e:
        logger.exception(
            "Permanent session deletion failed: %s",
            session_id,
        )
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )
# Process user query through Master Agent
@app.post("/query")
def query(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty.",
        )
    if not request.session_id.strip():
        raise HTTPException(
            status_code=400,
            detail="session_id is required.",
        )
    token = set_session_id(
        request.session_id
    )
    try:
        # Save user message to local history
        add_message(
            request.session_id,
            "user",
            request.query,
        )
        # Save user message to MySQL history
        save_master_history(
            request.session_id,
            "user",
            request.query,
        )
        initial_state = {
            "messages": [
                {
                    "role": "user",
                    "content": request.query,
                }
            ],
            "sql_query": None,
            "session_id": request.session_id,
        }
        logger.info(
            "Starting master query: %s",
            request.query,
        )
        # Invoke Master Agent graph
        result = master_graph.invoke(
            initial_state
        )
        messages = result.get(
            "messages",
            []
        )
        if not messages:
            raise HTTPException(
                status_code=500,
                detail="No response generated.",
            )
        final_message = messages[-1]
        response_text = getattr(
            final_message,
            "content",
            str(final_message),
        )
        if not isinstance(response_text, str):
            response_text = str(response_text)
        sql_query = result.get(
            "sql_query"
        )
        # Extract structured SQL execution result
        sql_result = None
        sql_result_match = re.search(
            r"\[SQL_RESULT\]\s*(.*?)\s*\[/SQL_RESULT\]",
            response_text,
            re.DOTALL,
        )
        if sql_result_match:
            raw_sql_result = (
                sql_result_match.group(1).strip()
            )
            try:
                sql_result = json.loads(
                    raw_sql_result
                )
            except Exception:
                sql_result = raw_sql_result
            response_text = re.sub(
                r"\[SQL_RESULT\].*?\[/SQL_RESULT\]",
                "",
                response_text,
                flags=re.DOTALL,
            ).strip()
        history_content = response_text
        # Add generated SQL query to saved history
        if sql_query:
            history_content = (
                f"{response_text}\n\n"
                f"**🔍 SQL Query**\n\n"
                f"```sql\n"
                f"{sql_query}\n"
                f"```"
            )
        # Save assistant response to local history
        add_message(
            request.session_id,
            "assistant",
            history_content,
        )
        # Save assistant response to MySQL history
        save_master_history(
            request.session_id,
            "assistant",
            history_content,
        )
        logger.info(
            "Master query completed"
        )
        return {
            "query": request.query,
            "response": response_text,
            "sql_query": sql_query,
            "sql_result": sql_result,
            "session_id": request.session_id,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(
            "Master query failed"
        )
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )
    finally:
        reset_session_id(token)
# Run the FastAPI server directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
    )