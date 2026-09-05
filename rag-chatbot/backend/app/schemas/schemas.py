from pydantic import BaseModel
# Request model for chat messages
class ChatRequest(BaseModel):
    message: str
# Response model for chat output
class ChatResponse(BaseModel):
    response: str