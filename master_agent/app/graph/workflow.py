import re
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition
from .state import MasterState
from .nodes import assistant, tool_node
def execute_tools(state: MasterState):
    result=tool_node.invoke(state)
    update={"messages": result.get("messages", [])}
    for message in update["messages"]:
        content=getattr(message, "content", "")
        if not isinstance(content, str):
            continue
        sql_match=re.search(r"\[SQL_QUERY\]\s*(.*?)\s*\[/SQL_QUERY\]", content, re.DOTALL)
        if sql_match:
            update["sql_query"]=sql_match.group(1).strip()
            break
    return update
builder=StateGraph(MasterState)
builder.add_node("assistant", assistant)
builder.add_node("tools", execute_tools)
builder.add_edge(START, "assistant")
builder.add_conditional_edges(
    "assistant",
    tools_condition,
    {
        "tools": "tools",
        "__end__": "__end__",
    }
)
builder.add_edge("tools", "assistant")
master_graph=builder.compile()