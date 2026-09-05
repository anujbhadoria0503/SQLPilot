import requests
from langchain_core.tools import tool
RAG_BACKEND_URL = "http://127.0.0.1:8001"
@tool
def call_rag_agent(query: str) -> str:
    """
    Use this tool for information that comes from uploaded PDF or DOCX
    documents.
    IMPORTANT:
    - Employee IDs such as EMP-1001, EMP-1002, etc. refer to employee
      information stored in uploaded documents.
    - Questions asking for an employee's role, name, department, status,
      or other employee details from uploaded documents MUST use this tool.
    - Use this tool for document content, tables, headings, policies,
      and facts contained in uploaded documents.
    - Do NOT use the SQL Agent for document-based questions.
    """
    if not query or not query.strip():
        return "Empty RAG query received."
    try:
        response = requests.post(
            f"{RAG_BACKEND_URL}/ask-conversation",
            json={
                "message": query.strip()
            },
            timeout=120
        )
        if response.status_code != 200:
            return (
                f"RAG Agent error: HTTP {response.status_code} - "
                f"{response.text}"
            )
        data = response.json()
        answer = data.get("response", "")
        if not answer:
            return "RAG Agent returned an empty response."
        return str(answer)
    except requests.exceptions.Timeout:
        return "RAG Agent timed out."
    except requests.exceptions.ConnectionError:
        return (
            "RAG Agent is not reachable. "
            "Make sure the RAG Backend is running on port 8001."
        )
    except Exception as e:
        return f"RAG Agent failed: {e}"