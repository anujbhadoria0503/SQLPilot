from langchain_core.messages import SystemMessage
from langgraph.graph import MessagesState
from langgraph.prebuilt import ToolNode

from ..services.llm_service import get_llm
from ..tools.sql_tool import call_sql_agent
from ..tools.rag_tool import call_rag_agent


tools = [
    call_sql_agent,
    call_rag_agent,
]


llm = get_llm()


llm_with_tools = llm.bind_tools(
    tools
)


sys_msg = SystemMessage(
    content="""
You are the Master Agent.

Your job is to understand the user's request and
delegate it to the correct specialist agent.

Available specialist agents:

1. SQL Agent
   Use call_sql_agent for:
   - sales questions
   - database questions
   - structured data
   - calculations based on database data
   - SQL operations

2. RAG Agent
   Use call_rag_agent for:
   - questions about uploaded documents
   - document content
   - policies
   - information that must come from documents

Rules:

- Do not answer database questions yourself.
- Do not answer document questions yourself.
- Delegate to the appropriate specialist agent.
- For questions requiring both database and document information,
  use both specialist agents.
- After receiving the specialist result, provide one clear final answer.
- Never invent information.
"""
)


def assistant(state: MessagesState):
    """
    Master LLM ko current messages deta hai
    aur specialist tool call generate karta hai.
    """

    response = llm_with_tools.invoke(
        [sys_msg] + state["messages"]
    )

    return {
        "messages": [response]
    }


tool_node = ToolNode(tools)
