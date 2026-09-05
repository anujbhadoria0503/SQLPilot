from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition

from .state import MasterState
from .nodes import assistant, tool_node


builder = StateGraph(MasterState)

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
        "__end__": "__end__",
    },
)

builder.add_edge(
    "tools",
    "assistant"
)

master_graph = builder.compile()
