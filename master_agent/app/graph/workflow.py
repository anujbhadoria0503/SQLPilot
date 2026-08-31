from langgraph.graph import (
    StateGraph,
    START,
)

from langgraph.prebuilt import tools_condition

from .state import MasterState
from .nodes import assistant, tool_node


builder = StateGraph(
    MasterState
)


# Master Assistant node
builder.add_node(
    "assistant",
    assistant
)


# Tool execution node
builder.add_node(
    "tools",
    tool_node
)


# START → Assistant
builder.add_edge(
    START,
    "assistant"
)


# Assistant → Tools OR END
builder.add_conditional_edges(
    "assistant",
    tools_condition,
    {
        "tools": "tools",
        "__end__": "__end__",
    }
)


# Tool result → Assistant
builder.add_edge(
    "tools",
    "assistant"
)


# Compile Master graph
master_graph = builder.compile()
