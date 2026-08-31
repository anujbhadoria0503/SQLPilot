import subprocess
from pathlib import Path
from langchain_core.tools import tool
BASE_DIR = Path(
    __file__
).resolve().parents[3]
RAG_PROJECT = BASE_DIR / "rag-chatbot"
RAG_BACKEND = (
    RAG_PROJECT / "backend"
)
RAG_PYTHON = (
    RAG_PROJECT
    / ".venv"
    / "bin"
    / "python"
)
@tool
def call_rag_agent(query: str) -> str:
    """
    Existing rag-chatbot RAG agent ko directly invoke karta hai.
    """
    if not RAG_PYTHON.exists():
        return "RAG Agent Python environment not found."
    python_code = r'''
import sys
from app.db.models import ChatRequest
from app.api.routes.ask_conversation import ask_conversation
query = sys.stdin.read().strip()
if not query:
    print("Empty RAG query received.")
    sys.exit(0)
request = ChatRequest(
    message=query
)
result = ask_conversation(
    request
)
answer = getattr(
    result,
    "response",
    ""
)
print(str(answer))
'''
    try:
        process = subprocess.run(
            [
                str(RAG_PYTHON),
                "-c",
                python_code,
            ],
            input=query,
            text=True,
            capture_output=True,
            timeout=300,
            cwd=RAG_BACKEND,
        )
        if process.returncode != 0:
            error = (
                process.stderr.strip()
                or "RAG Agent failed."
            )
            return f"RAG Agent error: {error}"
        response = process.stdout.strip()
        if not response:
            return "RAG Agent returned an empty response."
        return response
    except subprocess.TimeoutExpired:
        return "RAG Agent timed out."
    except Exception as e:
        return f"RAG Agent failed: {e}"
