from typing import Annotated, TypedDict, Optional
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # This keeps track of the chat history
    messages: Annotated[list[BaseMessage], add_messages]
    
    # This stores the user's data so the agent can access it anytime
    birth_details: Optional[dict]
    chart_data: Optional[dict]
    
    # Internal agent tracking
    session_id: Optional[str]
    intent: Optional[str]
    tool_calls_made: int