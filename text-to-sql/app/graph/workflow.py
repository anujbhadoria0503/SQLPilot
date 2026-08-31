from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition
from .nodes import assistant, tool_node
from langgraph.graph import MessagesState
builder = StateGraph(
    MessagesState
)
# Assistant node
builder.add_node(
    "assistant",
    assistant
)
# Tool node
builder.add_node(
    "tools",
    tool_node
)
# START → assistant
builder.add_edge(
    START,
    "assistant"
)
# Assistant → tools OR END
builder.add_conditional_edges(
    "assistant",
    tools_condition
)
# Tools → assistant
builder.add_edge(
    "tools",
    "assistant"
)
sql_graph = builder.compile()
