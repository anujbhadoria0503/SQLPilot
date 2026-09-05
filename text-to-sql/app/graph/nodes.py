from langchain_core.messages import SystemMessage
from langgraph.graph import MessagesState
from langgraph.prebuilt import ToolNode
from ..services.llm_service import get_llm
from ..tools.schema_tool import get_schema
from ..tools.sql_validator import validate_sql
from ..tools.sql_executor import execute_sql
# Define available SQL tools
tools = [
    get_schema,
    validate_sql,
    execute_sql,
]
# Create LLM instance
llm = get_llm()
# Bind tools to LLM
llm_with_tools = llm.bind_tools(tools)
# Define system instructions for SQL agent
sys_msg = SystemMessage(content="""
You are a SQL database specialist agent.

You have three tools:

1. get_schema
2. validate_sql
3. execute_sql

IMPORTANT:
The LLM must decide when to call each tool.

Do NOT manually execute tools through Python code.

For every database question:

1. First call get_schema exactly once.
2. Read the schema returned by get_schema.
3. Generate SQL using only the returned schema.
4. Call validate_sql with the generated SQL.
5. If validation succeeds, call execute_sql with the same SQL.
6. Read the result returned by execute_sql.
7. After successful execute_sql, stop calling tools and return the
   final answer containing the SQL query and the result.

IMPORTANT TOOL RULES:

- Never call get_schema more than once for the same request.
- Never call validate_sql before get_schema.
- Never call execute_sql before successful validation.
- Never call validate_sql repeatedly for the same SQL.
- Never call execute_sql repeatedly for the same SQL.
- After successful execute_sql, do not call another tool.
- Do not invent tables.
- Do not invent columns.
- Use only tables and columns returned by get_schema.

Allowed SQL operations:

SELECT
INSERT
UPDATE
DELETE

Never use:

DROP
ALTER
TRUNCATE
CREATE
ATTACH
DETACH
PRAGMA
VACUUM

UPDATE and DELETE must contain a WHERE clause.

Return a clear final answer with:
- SQL query
- database result
""")
# Invoke LLM with current conversation state
def assistant(state: MessagesState):
    response = llm_with_tools.invoke(
        [sys_msg] + state["messages"]
    )
    return {
        "messages": [response]
    }
# Create LangGraph tool node
tool_node = ToolNode(tools)