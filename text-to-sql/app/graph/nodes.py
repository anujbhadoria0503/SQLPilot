from langchain_core.messages import SystemMessage
from langgraph.graph import MessagesState
from langgraph.prebuilt import ToolNode
from ..services.llm_service import get_llm
from ..tools.schema_tool import get_schema
from ..tools.sql_validator import validate_sql
from ..tools.sql_executor import execute_sql
tools = [
    get_schema,
    validate_sql,
    execute_sql,
]
llm = get_llm()
llm_with_tools = llm.bind_tools(
    tools
)
sys_msg = SystemMessage(
    content="""
You are a SQL database agent.
Follow this workflow:
1. Call get_schema() first.
2. Understand the user's request.
3. Generate SQL using only available tables and columns.
4. Call validate_sql() before execution.
5. Execute SQL only after successful validation.
6. Return the generated SQL and final database result.
Allowed operations:
SELECT
INSERT
UPDATE
DELETE
Never use:
DROP
ALTER
CREATE
TRUNCATE
Never invent table or column names.
Never execute SQL before validation.
"""
)
def assistant(state: MessagesState):
    """
    LLM ko current conversation/messages deta hai
    aur uska response state mein add karta hai.
    """
    response = llm_with_tools.invoke(
        [sys_msg] + state["messages"]
    )
    return {
        "messages": [response]
    }
tool_node = ToolNode(tools)
