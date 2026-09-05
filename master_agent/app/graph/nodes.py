import re
from langchain_core.messages import SystemMessage
from langgraph.prebuilt import ToolNode
from ..services.llm_service import get_llm
from ..tools.sql_tool import call_sql_agent
from ..tools.rag_tool import call_rag_agent
tools=[call_sql_agent,call_rag_agent]
llm=get_llm()
llm_with_tools=llm.bind_tools(tools)
sys_msg=SystemMessage(content="""
You are the Master Agent.
Your job is to understand the user's request and delegate it to the correct specialist agent.
Available specialist agents:
1. SQL Agent
   Use call_sql_agent ONLY for:
   - sales questions
   - database questions
   - structured data queries
   - calculations based on database data
   - SQL operations
   - questions that clearly require querying database tables
2. RAG Agent
   Use call_rag_agent for:
   - questions about uploaded PDF or DOCX documents
   - document content
   - employee information mentioned in uploaded documents
   - employee IDs such as EMP-1001, EMP-1002, etc. when the information is from an uploaded document
   - policies
   - paragraphs, tables, headings, or facts contained in uploaded documents
   - questions asking about a person's role, department, status, name, or other information contained in an uploaded document
IMPORTANT TOOL SELECTION RULES:
- If the question refers to information that should come from an uploaded document, call call_rag_agent.
- If the question contains an employee ID such as EMP-1001 and asks for information about that employee, treat it as a document question and call call_rag_agent unless the user explicitly asks for database information.
- Do NOT send document questions to call_sql_agent.
- Do NOT assume that an employee ID is a database query just because it looks like an identifier.
- Use call_sql_agent when the question clearly asks for database/SQL information such as sales, totals, averages, counts, products, customers, or other structured database calculations.
- For questions requiring both database and document information, use both specialist agents.
- Do not answer database questions yourself.
- Do not answer document questions yourself.
- After receiving the specialist result, provide one clear final answer.
- Never invent information.
""")
def assistant(state):
    response=llm_with_tools.invoke([sys_msg]+state["messages"])
    return {"messages":[response]}
tool_node=ToolNode(tools)