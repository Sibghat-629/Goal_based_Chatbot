"""
NexusAI FastAPI Server - Enterprise API Layer (SQLite Edition)
"""
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import json
import shutil
import os

from app.core.database import get_db, init_db
from app.core.config import get_settings
from app.services.chat_service import ChatService, SQLiteChatMessageHistory
from app.services.knowledge_service import KnowledgeService
from app.models.models import User, Conversation

settings = get_settings()
app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup
@app.on_event("startup")
def startup_event():
    init_db()

# Schemas
class ChatRequest(BaseModel):
    username: str
    conversation_id: Optional[str] = None
    message: str
    research_mode: bool = False

class UserResponse(BaseModel):
    username: str
    display_name: str

# Endpoints
@app.get("/")
def read_root():
    return {"status": "online", "app": settings.APP_NAME, "version": settings.APP_VERSION}

@app.get("/stats/{username}")
def get_user_stats(username: str, db: Session = Depends(get_db)):
    service = ChatService(db)
    return service.get_user_stats(username)

@app.post("/upload-knowledge")
async def upload_knowledge(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Save file temporarily
    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        service = KnowledgeService()
        chunks = await service.ingest_pdf(temp_path)
        return {"status": "success", "chunks_ingested": chunks, "filename": file.filename}
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.post("/users")
def get_or_create_user(username: str, db: Session = Depends(get_db)):
    service = ChatService(db)
    user = service.get_or_create_user(username)
    return {"username": user.username, "display_name": user.display_name}

@app.get("/conversations/{username}")
def list_conversations(username: str, db: Session = Depends(get_db)):
    service = ChatService(db)
    user = service.get_or_create_user(username)
    convs = service.get_user_conversations(user.id)
    return [{"conversation_id": c.conversation_id, "title": c.title, "updated_at": c.updated_at.isoformat()} for c in convs]

@app.post("/conversations")
def create_conversation(username: str, title: Optional[str] = None, db: Session = Depends(get_db)):
    service = ChatService(db)
    user = service.get_or_create_user(username)
    conv = service.create_conversation(user.id, title=title)
    return {"conversation_id": conv.conversation_id, "title": conv.title}

@app.post("/chat")
async def chat_endpoint(request: ChatRequest, db: Session = Depends(get_db)):
    service = ChatService(db)
    user = service.get_or_create_user(request.username)
    
    conv_id = request.conversation_id
    if not conv_id:
        conv = service.create_conversation(user.id)
        conv_id = conv.conversation_id
    
    async def event_generator():
        yield f"CONV_ID:{conv_id}\n"
        async for chunk in service.stream_chat(conv_id, request.message, research_mode=request.research_mode):
            yield chunk

    return StreamingResponse(event_generator(), media_type="text/plain")

@app.get("/history/{conversation_id}")
def get_history(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    chat_memory = SQLiteChatMessageHistory(conversation_id=conversation_id, db=db)
    
    messages = []
    for m in chat_memory.messages:
        role = "user" if m.type == "human" else "assistant"
        messages.append({
            "role": role,
            "content": m.content,
            "created_at": conv.updated_at.isoformat()
        })
    return {"conversation_id": conversation_id, "messages": messages}
