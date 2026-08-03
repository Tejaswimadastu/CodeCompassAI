from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RepositoryOut(BaseModel):
    id: str
    name: str
    clone_url: Optional[str] = None
    local_path: str
    primary_language: Optional[str] = None
    status: str
    size_bytes: int
    file_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class RepositoryImport(BaseModel):
    clone_url: str
    name: Optional[str] = None

class RepositorySearch(BaseModel):
    query: str
    k: Optional[int] = 5
