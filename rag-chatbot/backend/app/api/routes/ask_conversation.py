import uuid
import shutil
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Request
from app.db.connection import session_scope
from app.db.models import ChatRequest, ChatResponse, Conversation, Message
from app.services.embedding import create_embeddings
from app.services.qdrant_service import search_similar, delete_session_documents
from app.services.llm_service import ask_groq
router = APIRouter()
# Handle document-based conversation
@router.post("/ask-conversation", response_model=ChatResponse)
def ask_conversation(request: ChatRequest, http_request: Request):
    from_master = http_request.headers.get("X-SQLPilot-Master") == "true"
    session_id = request.session_id
    if not session_id:
        session_id = str(uuid.uuid4())
    with session_scope() as session:
        conversation = session.query(Conversation).filter(Conversation.session_id == session_id).first()
        if not conversation:
            conversation = Conversation(
                session_id=session_id,
                title=request.message[:100],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            session.add(conversation)
            session.commit()
        if not from_master:
            user_message = Message(
                session_id=session_id,
                role="user",
                content=request.message,
                created_at=datetime.utcnow(),
            )
            session.add(user_message)
            session.commit()
    query_chunks = [{"text": request.message}]
    embeddings = create_embeddings(query_chunks)
    if len(embeddings) == 0:
        retrieved_chunks = []
    else:
        retrieved_chunks = search_similar(
            embeddings[0],
            top_k=5,
            question=request.message,
            filename=request.filename,
            session_id=session_id,
        )
    context = "\n\n".join(chunk.get("text", "") for chunk in retrieved_chunks if chunk.get("text"))
    answer = ask_groq(request.message, context)
    with session_scope() as session:
        if not from_master:
            assistant_message = Message(
                session_id=session_id,
                role="assistant",
                content=answer,
                created_at=datetime.utcnow(),
            )
            session.add(assistant_message)
            conversation = session.query(Conversation).filter(Conversation.session_id == session_id).first()
            if conversation:
                conversation.updated_at = datetime.utcnow()
            session.commit()
    return ChatResponse(
        response=answer,
        session_id=session_id,
        retrieved_chunks=retrieved_chunks,
    )
# Get all conversations
@router.get("/conversations")
def get_conversations():
    with session_scope() as session:
        conversations = session.query(Conversation).order_by(Conversation.updated_at.desc()).all()
        return [
            {
                "session_id": conversation.session_id,
                "title": conversation.title,
                "created_at": conversation.created_at,
                "updated_at": conversation.updated_at,
            }
            for conversation in conversations
        ]
# Permanently delete complete RAG session data
@router.delete("/conversations/{session_id}")
def delete_conversation(session_id: str):
    session_id = session_id.strip()
    if not session_id:
        return {
            "success": False,
            "message": "session_id is required",
        }
    # Delete Qdrant vectors and Document records
    delete_session_documents(session_id)
    # Delete Conversation and its Messages
    with session_scope() as session:
        conversation = session.query(Conversation).filter(Conversation.session_id == session_id).first()
        if conversation:
            session.delete(conversation)
            session.commit()
    # Delete physical uploaded PDF/DOCX files
    base_dir = Path(__file__).resolve().parents[3]
    upload_session_dir = base_dir / "uploads" / "sessions" / session_id
    if upload_session_dir.exists():
        shutil.rmtree(upload_session_dir)
    return {
        "success": True,
        "message": "RAG session permanently deleted",
        "session_id": session_id,
    }
# Master Agent uses this endpoint for permanent deletion
@router.delete("/delete-session")
def delete_session(session_id: str):
    return delete_conversation(session_id)