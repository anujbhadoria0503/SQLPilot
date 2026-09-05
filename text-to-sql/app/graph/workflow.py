from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import tools_condition
from .nodes import assistant, tool_node
# Create LangGraph state graph
builder = StateGraph(MessagesState)
builder.add_node(
    "assistant",
    assistant
)
builder.add_node(
    "tools",
    tool_node
)
builder.add_edge(
    START,
    "assistant"
)
builder.add_conditional_edges(
    "assistant",
    tools_condition,
    {
        "tools": "tools",
        "__end__": END,
    },
)
builder.add_edge(
    "tools",
    "assistant"
)
# Compile the SQL graph
sql_graph = builder.compile()