import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, DateTime, Float, Integer, ForeignKey, JSON, Index, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

class AIConversation(BaseModel):
    __tablename__ = "ai_conversations"
    __test__ = False

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)  # active, archived

    messages = relationship("AIMessage", backref="conversation", cascade="all, delete-orphan")

class AIMessage(BaseModel):
    __tablename__ = "ai_messages"
    __test__ = False

    conversation_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)  # user, assistant, system
    content: Mapped[str] = mapped_column(String, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    citations = relationship("AICitation", backref="message", cascade="all, delete-orphan")

class AIPrompt(BaseModel):
    __tablename__ = "ai_prompts"
    __test__ = False

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    content: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)  # coding, architecture, security, etc.
    tags: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

class KnowledgeSource(BaseModel):
    __tablename__ = "knowledge_sources"
    __test__ = False

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # markdown, pdf, docx, source_code, openapi, sql, yaml, json
    content: Mapped[str] = mapped_column(String, nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_indexed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

class AIEmbedding(BaseModel):
    __tablename__ = "ai_embeddings"
    __test__ = False

    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("knowledge_sources.id", ondelete="CASCADE"), nullable=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)  # chunk, file
    text_content: Mapped[str] = mapped_column(String, nullable=False)
    embedding: Mapped[dict] = mapped_column(JSON, nullable=False)  # list of floats stored as JSON

    source = relationship("KnowledgeSource", backref="embeddings")

class VectorMetadata(BaseModel):
    __tablename__ = "vector_metadata"
    __test__ = False

    embedding_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("ai_embeddings.id", ondelete="CASCADE"), nullable=False)
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[str] = mapped_column(String(1024), nullable=False)

    embedding_obj = relationship("AIEmbedding", backref="metadata_entries")

class AgentTask(BaseModel):
    __tablename__ = "agent_tasks"
    __test__ = False

    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True)
    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)  # coding, security, devops, etc.
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, in_progress, completed, failed
    task_input: Mapped[str] = mapped_column(String, nullable=False)
    task_output: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

class AgentMemory(BaseModel):
    __tablename__ = "agent_memories"
    __test__ = False

    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)
    memory_key: Mapped[str] = mapped_column(String(255), nullable=False)
    memory_value: Mapped[str] = mapped_column(String, nullable=False)

class AICitation(BaseModel):
    __tablename__ = "ai_citations"
    __test__ = False

    message_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("ai_messages.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("knowledge_sources.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    snippet: Mapped[str] = mapped_column(String, nullable=False)

    source = relationship("KnowledgeSource")

# Indexes
Index("ix_ai_conversations_user_id", AIConversation.user_id)
Index("ix_ai_messages_conversation_id", AIMessage.conversation_id)
Index("ix_knowledge_sources_type", KnowledgeSource.source_type)
Index("ix_agent_tasks_status", AgentTask.status)
