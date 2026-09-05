import os
import re
import subprocess
import json
from langchain_core.tools import tool
from ..services.session_context import get_session_id
# Locate the SQL specialist project
SQL_PROJECT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../../../text-to-sql",
    )
)
# Set the Python executable for the SQL project
SQL_PYTHON = os.path.join(
    SQL_PROJECT,
    ".venv",
    "bin",
    "python",
)
# Delegate SQL questions to the SQL specialist agent
@tool
def call_sql_agent(query: str) -> str:
    """
    Delegate a database/SQL question to the SQL specialist agent.
    The SQL specialist agent itself decides when to call:
    get_schema, validate_sql, and execute_sql.
    """
    session_id = get_session_id()
    if not session_id:
        return "SQL session is not available."
    # Code executed inside the SQL specialist environment
    python_code = """
import sys
sys.path.insert(0, ".")
from app.graph.workflow import sql_graph
from langchain_core.messages import HumanMessage
query = sys.stdin.read()
result = sql_graph.invoke({
    "messages": [
        HumanMessage(content=query)
    ]
})
messages = result.get("messages", [])
# Capture the actual execute_sql ToolMessage result
for message in messages:
    message_name = getattr(message, "name", "")
    content = getattr(message, "content", "")
    if message_name == "execute_sql":
        print("[SQL_RESULT]")
        try:
            if isinstance(content, str):
                parsed_content = json.loads(content)
            else:
                parsed_content = content
            print(json.dumps(parsed_content))
        except Exception:
            print(str(content))
        print("[/SQL_RESULT]")
# Capture the final SQL Agent answer
for message in reversed(messages):
    content = getattr(message, "content", "")
    if not isinstance(content, str):
        continue
    if content.strip():
        print(content)
        break
"""
    env = os.environ.copy()
    env["SQLPILOT_SESSION_ID"] = session_id
    try:
        process = subprocess.run(
            [SQL_PYTHON, "-c", python_code],
            input=query,
            text=True,
            capture_output=True,
            timeout=180,
            cwd=SQL_PROJECT,
            env=env,
        )
        if process.returncode != 0:
            error = process.stderr.strip()
            if not error:
                error = process.stdout.strip()
            return f"SQL Agent failed: {error}"
        output = process.stdout.strip()
        if not output:
            return "SQL Agent returned an empty response."
        # Extract generated SQL query from the agent output
        sql_match = re.search(
            r"```sql\s*(.*?)\s*```",
            output,
            re.DOTALL | re.IGNORECASE,
        )
        if sql_match:
            sql = sql_match.group(1).strip()
            return (
                f"[SQL_QUERY]\n"
                f"{sql}\n"
                f"[/SQL_QUERY]\n\n"
                f"{output}"
            )
        return output
    except subprocess.TimeoutExpired:
        return "SQL Agent timed out."
    except Exception as e:
        return f"SQL Agent failed: {e}"