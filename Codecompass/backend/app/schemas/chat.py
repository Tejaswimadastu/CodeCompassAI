from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class ChatCreate(BaseModel):
    repository_id: str
    title: str

class ChatOut(BaseModel):
    id: str
    repository_id: str
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    content: str

class MessageOut(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    sources_json: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

    class Config:
        from_attributes = True
