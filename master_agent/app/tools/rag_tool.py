import requests
from langchain_core.tools import tool
from ..services.session_context import get_session_id
# RAG backend URL
RAG_BACKEND_URL = "http://127.0.0.1:8001"
# Delegate document questions to the RAG specialist agent
@tool
def call_rag_agent(query: str) -> str:
    """
    Delegate an uploaded-document question to the RAG specialist agent.
    """
    session_id = get_session_id()
    if not session_id:
        return "RAG session is not available."
    try:
        response = requests.post(
            f"{RAG_BACKEND_URL}/ask-conversation",
            headers={
                "X-SQLPilot-Master": "true",
            },
            json={
                "message": query.strip(),
                "session_id": session_id,
            },
            timeout=120,
        )
        if response.status_code != 200:
            return (
                f"RAG Agent error: HTTP "
                f"{response.status_code}: {response.text}"
            )
        data = response.json()
        answer = data.get("response", "")
        if not answer:
            return "RAG Agent returned an empty response."
        return str(answer)
    except requests.exceptions.Timeout:
        return "RAG Agent request timed out."
    except requests.exceptions.ConnectionError:
        return "RAG Agent is not reachable."
    except Exception as e:
        return f"RAG Agent failed: {e}"