from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.models import User, Repository, Chat, Message, CodeChunk, Embedding
from app.schemas.chat import ChatCreate, ChatOut, MessageCreate, MessageOut
from vector_store.embedder import query_repository_vector_index
from ai_engine.rag_engine import execute_rag_pipeline
from app.utils.logger import logger

router = APIRouter(prefix="/chats", tags=["Repository Chat"])

@router.post("/", response_model=ChatOut, status_code=status.HTTP_201_CREATED)
def create_chat_session(
    chat_in: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new interactive chat session linked to a repository."""
    # Confirm repository exists and is owned by current user
    repo = db.query(Repository).filter(
        Repository.id == chat_in.repository_id,
        Repository.owner_id == current_user.id
    ).first()
    
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found or access denied."
        )

    chat = Chat(
        user_id=current_user.id,
        repository_id=repo.id,
        title=chat_in.title
    )
    db.add(chat)
    db.commit()
    db.refresh(chat)
    
    return chat

@router.get("/", response_model=List[ChatOut])
def list_chat_sessions(
    repository_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve chat sessions for the authenticated user and repository."""
    return db.query(Chat).filter(
        Chat.user_id == current_user.id,
        Chat.repository_id == repository_id
    ).all()

@router.get("/{chat_id}/messages", response_model=List[MessageOut])
def get_message_history(
    chat_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve message logs history in chronological order for a chat session."""
    # Verify chat session ownership
    chat = db.query(Chat).filter(
        Chat.id == chat_id,
        Chat.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )
        
    return db.query(Message).filter(Message.chat_id == chat.id).order_by(Message.created_at.asc()).all()

@router.post("/{chat_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_chat_message(
    chat_id: str,
    msg_in: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submits a message:
    1. Triggers vector similarity check on repository.
    2. Gathers top 4 code chunks context.
    3. Feeds LLM RAG pipelines.
    4. Commits both user and assistant logs to DB history.
    """
    chat = db.query(Chat).filter(
        Chat.id == chat_id,
        Chat.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )

    # 1. Fetch relevant chunks from vector store using user query
    repo = chat.repository
    if repo.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository indices are still processing. Please wait until status is ready."
        )
        
    logger.info(f"Querying vector store for chat message. Query: '{msg_in.content[:40]}...'")
    vector_results = query_repository_vector_index(repo.id, msg_in.content, k=4)
    
    # Resolve vector IDs to chunk mappings
    context_chunks = []
    for vector_idx, score in vector_results:
        emb = db.query(Embedding).join(CodeChunk).filter(
            Embedding.vector_id == str(vector_idx),
            CodeChunk.repository_id == repo.id
        ).first()
        
        if emb and emb.chunk:
            chunk = emb.chunk
            context_chunks.append({
                "content": chunk.content,
                "filename": chunk.file.filename if chunk.file else "unknown",
                "path": chunk.file.path if chunk.file else "unknown",
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "type": chunk.type
            })

    # 2. Run RAG synthesis
    logger.info("Executing RAG code analysis...")
    ai_answer = execute_rag_pipeline(repo.id, msg_in.content, context_chunks)

    # 3. Persist messages to DB
    user_msg = Message(
        chat_id=chat.id,
        role="user",
        content=msg_in.content,
        sources_json=None
    )
    db.add(user_msg)
    
    assistant_msg = Message(
        chat_id=chat.id,
        role="assistant",
        content=ai_answer,
        sources_json=context_chunks
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    
    logger.info("Chat messages history committed successfully.")
    return assistant_msg
