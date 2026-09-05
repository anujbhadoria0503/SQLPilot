from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition
from .state import MasterState
from .nodes import assistant, tool_node
# Create the Master Agent state graph
builder = StateGraph(MasterState)
# Add assistant node
builder.add_node(
    "assistant",
    assistant
)
# Add tool execution node
builder.add_node(
    "tools",
    tool_node
)
# Start the graph with the assistant
builder.add_edge(
    START,
    "assistant"
)
# Route to tools or end based on assistant output
builder.add_conditional_edges(
    "assistant",
    tools_condition,
    {
        "tools": "tools",
        "__end__": "__end__",
    },
)
# Return to assistant after tool execution
builder.add_edge(
    "tools",
    "assistant"
)
# Compile the Master Agent graph
master_graph = builder.compile()