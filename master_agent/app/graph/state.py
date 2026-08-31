from langgraph.graph import MessagesState
from typing import Optional
class MasterState(MessagesState):
    """
    Master Agent ka shared conversation state.
    """
    sql_query: Optional[str] = None
