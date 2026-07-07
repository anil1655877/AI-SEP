import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class CitationResponse(BaseModel):
    title: str
    snippet: str

    model_config = {"from_attributes": True}

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[uuid.UUID] = None
    agent_type: Optional[str] = "coding"  # coding, architecture, devops, security, etc.

class ChatResponse(BaseModel):
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    content: str
    citations: List[CitationResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}

class KnowledgeIngestRequest(BaseModel):
    title: str
    source_type: str  # markdown, pdf, docx, source_code, openapi, sql, yaml, json
    content: str
    file_path: Optional[str] = None

class KnowledgeIngestResponse(BaseModel):
    id: uuid.UUID
    title: str
    source_type: str
    is_indexed: bool

    model_config = {"from_attributes": True}

class AgentTaskCreate(BaseModel):
    agent_type: str
    task_input: str
    conversation_id: Optional[uuid.UUID] = None

class AgentTaskResponse(BaseModel):
    id: uuid.UUID
    conversation_id: Optional[uuid.UUID] = None
    agent_type: str
    status: str
    task_input: str
    task_output: Optional[str] = None
    metadata_json: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}

class AIPromptCreate(BaseModel):
    name: str
    content: str
    category: str
    tags: Optional[Dict[str, Any]] = Field(default_factory=dict)

class AIPromptResponse(BaseModel):
    id: uuid.UUID
    name: str
    content: str
    category: str
    tags: Dict[str, Any] = {}

    model_config = {"from_attributes": True}

class ConversationResponse(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
