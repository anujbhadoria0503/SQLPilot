from langgraph.graph import MessagesState
from typing import Optional
# Define shared Master Agent conversation state
class MasterState(MessagesState):
    """
    Master Agent ka shared conversation state.
    """
    sql_query: Optional[str] = None