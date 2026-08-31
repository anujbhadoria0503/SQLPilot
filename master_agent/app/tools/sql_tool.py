import re
import subprocess
from pathlib import Path
from langchain_core.tools import tool
BASE_DIR=Path(__file__).resolve().parents[3]
SQL_PROJECT=BASE_DIR/"text-to-sql"
SQL_PYTHON=SQL_PROJECT/".venv"/"bin"/"python"
@tool
def call_sql_agent(query:str)->str:
    """Existing Text-to-SQL agent ko directly invoke karta hai.
    SQL query aur final result return karta hai."""
    if not SQL_PYTHON.exists():
        return "SQL Agent Python environment not found."
    python_code=r'''
import sys
from langchain_core.messages import HumanMessage
from app.graph.workflow import sql_graph
query=sys.stdin.read().strip()
if not query:
    print("Empty SQL query received.")
    sys.exit(0)
state={"messages":[HumanMessage(content=query)]}
result=sql_graph.invoke(state)
messages=result.get("messages",[])
if not messages:
    print("SQL Agent returned no response.")
    sys.exit(0)
final_message=messages[-1]
content=getattr(final_message,"content","")
print(str(content))
'''
    try:
        process=subprocess.run([str(SQL_PYTHON),"-c",python_code],input=query,text=True,capture_output=True,timeout=180,cwd=SQL_PROJECT)
        if process.returncode!=0:
            error=process.stderr.strip() or "SQL Agent failed."
            return f"SQL Agent error: {error}"
        response=process.stdout.strip()
        if not response:
            return "SQL Agent returned an empty response."
        sql_match=re.search(r"```sql\s*(.*?)\s*```",response,re.IGNORECASE|re.DOTALL)
        if sql_match:
            sql_query=sql_match.group(1).strip()
            return f"[SQL_QUERY]\n{sql_query}\n[/SQL_QUERY]\n\n{response}"
        return response
    except subprocess.TimeoutExpired:
        return "SQL Agent timed out."
    except Exception as e:
        return f"SQL Agent failed: {e}"