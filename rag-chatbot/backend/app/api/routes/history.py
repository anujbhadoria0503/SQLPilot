from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel
from app.db.connection import session_scope
from app.db.models import Conversation, Message
router = APIRouter()
# Request model for saving chat history
class HistoryRequest(BaseModel):
    session_id: str
    role: str
    content: str
# Save user or assistant message to conversation history
@router.post("/save-history")
def save_history(request: HistoryRequest):
    if not request.session_id.strip():
        return {
            "success": False,
            "message": "session_id is required",
        }
    if request.role not in {"user", "assistant"}:
        return {
            "success": False,
            "message": "role must be user or assistant",
        }
    if not request.content.strip():
        return {
            "success": False,
            "message": "content is required",
        }
    now = datetime.utcnow()
    with session_scope() as session:
        conversation = (
            session.query(Conversation)
            .filter(
                Conversation.session_id == request.session_id
            )
            .first()
        )
        if not conversation:
            conversation = Conversation(
                session_id=request.session_id,
                title=request.content[:100],
                created_at=now,
                updated_at=now,
            )
            session.add(conversation)
            session.flush()
        else:
            conversation.updated_at = now
        message = Message(
            session_id=request.session_id,
            role=request.role,
            content=request.content,
            created_at=now,
        )
        session.add(message)
        session.commit()
    return {
        "success": True,
        "session_id": request.session_id,
        "role": request.role,
    }