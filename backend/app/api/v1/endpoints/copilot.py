import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.copilot import (
    ChatRequest,
    ChatResponse,
    KnowledgeIngestRequest,
    KnowledgeIngestResponse,
    AgentTaskCreate,
    AgentTaskResponse,
    AIPromptCreate,
    AIPromptResponse,
    ConversationResponse,
)
from app.repositories.copilot import (
    AIConversationRepository,
    AIMessageRepository,
    AIPromptRepository,
    AIEmbeddingRepository,
    AgentTaskRepository,
    AgentMemoryRepository,
    KnowledgeSourceRepository,
    AICitationRepository,
)
from app.services.copilot import KnowledgeService, AgentOrchestrator, AIChatService
from app.models.copilot import AIConversation, AIPrompt, AgentTask

router = APIRouter(prefix="/copilot", tags=["AI Copilot & Multi-Agent Orchestrator"])

# Service Helpers
def get_chat_service(db: AsyncSession = Depends(get_db)) -> AIChatService:
    return AIChatService(AIConversationRepository(db), AIMessageRepository(db), AICitationRepository(db))

def get_knowledge_service(db: AsyncSession = Depends(get_db)) -> KnowledgeService:
    return KnowledgeService(KnowledgeSourceRepository(db), AIEmbeddingRepository(db))

def get_agent_orchestrator(db: AsyncSession = Depends(get_db)) -> AgentOrchestrator:
    return AgentOrchestrator(AgentTaskRepository(db), AgentMemoryRepository(db))

def get_prompt_repo(db: AsyncSession = Depends(get_db)) -> AIPromptRepository:
    return AIPromptRepository(db)

@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(require_permission("copilot.chat"))])
async def chat_completion(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    service: AIChatService = Depends(get_chat_service),
):
    """Trigger AI Copilot multi-turn chat completion with RAG sources."""
    try:
        resp = await service.chat_completion(request.message, request.conversation_id, request.agent_type, db)
        await db.commit()
        return resp
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/conversations", response_model=List[ConversationResponse], dependencies=[Depends(require_permission("copilot.chat"))])
async def list_conversations(
    service: AIChatService = Depends(get_chat_service),
):
    """List all AI conversations."""
    return await service.list_all()

@router.post("/knowledge/ingest", response_model=KnowledgeIngestResponse, dependencies=[Depends(require_permission("knowledge.manage"))])
async def ingest_knowledge(
    request: KnowledgeIngestRequest,
    db: AsyncSession = Depends(get_db),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    """Ingest document contents, chunk text, and calculate search embeddings."""
    try:
        source = await service.ingest_document(request.title, request.source_type, request.content, request.file_path)
        await db.commit()
        return source
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/agents/run", response_model=AgentTaskResponse, dependencies=[Depends(require_permission("agent.execute"))])
async def run_agent_task(
    request: AgentTaskCreate,
    db: AsyncSession = Depends(get_db),
    service: AgentOrchestrator = Depends(get_agent_orchestrator),
):
    """Trigger a collaborative background task with specialized agent roles."""
    try:
        task = await service.run_task(request.agent_type, request.task_input, request.conversation_id)
        await db.commit()
        return task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/tasks", response_model=List[AgentTaskResponse], dependencies=[Depends(require_permission("agent.execute"))])
async def list_agent_tasks(
    service: AgentOrchestrator = Depends(get_agent_orchestrator),
):
    """List executed AI agent tasks."""
    return await service.list_all()

@router.post("/prompts", response_model=AIPromptResponse, dependencies=[Depends(require_permission("knowledge.manage"))])
async def create_prompt(
    request: AIPromptCreate,
    db: AsyncSession = Depends(get_db),
    repo: AIPromptRepository = Depends(get_prompt_repo),
):
    """Register custom prompt library templates."""
    try:
        prompt = await repo.create(request.dict())
        await db.commit()
        return prompt
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/prompts", response_model=List[AIPromptResponse], dependencies=[Depends(require_permission("copilot.chat"))])
async def list_prompts(
    db: AsyncSession = Depends(get_db),
):
    """List prompt library collections."""
    stmt = select(AIPrompt).order_by(AIPrompt.name)
    return list((await db.execute(stmt)).scalars().all())
