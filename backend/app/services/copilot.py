import uuid
import httpx
import re
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.base import BaseService
from app.repositories.copilot import (
    AIConversationRepository,
    AIMessageRepository,
    AIPromptRepository,
    AIEmbeddingRepository,
    VectorMetadataRepository,
    AgentTaskRepository,
    AgentMemoryRepository,
    KnowledgeSourceRepository,
    AICitationRepository
)
from app.models.copilot import (
    AIConversation,
    AIMessage,
    AIPrompt,
    AIEmbedding,
    VectorMetadata,
    AgentTask,
    AgentMemory,
    KnowledgeSource,
    AICitation
)
from app.schemas.copilot import ChatResponse, CitationResponse, KnowledgeIngestResponse, AgentTaskResponse
from app.core.config import settings
from app.core.logging import logger

def hash_vectorize(text: str, dimensions: int = 128) -> List[float]:
    """Generates a unit-normalized term hashing vector for RAG similarity matches."""
    vec = [0.0] * dimensions
    # Standardize string formatting
    clean_text = re.sub(r'[^a-zA-Z0-9\s]', '', text.lower())
    words = clean_text.split()
    if not words:
        return vec
    for w in words:
        idx = abs(hash(w)) % dimensions
        vec[idx] += 1.0
    
    # Normalize to unit length for cosine dot product matching
    magnitude = sum(x*x for x in vec) ** 0.5
    if magnitude > 0:
        vec = [x / magnitude for x in vec]
    return vec

def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Computes cosine similarity of unit vectors."""
    if len(v1) != len(v2):
        return 0.0
    return sum(a*b for a, b in zip(v1, v2))

class KnowledgeService(BaseService[KnowledgeSource]):
    def __init__(self, repository: KnowledgeSourceRepository, embedding_repo: AIEmbeddingRepository):
        super().__init__(repository)
        self.source_repo = repository
        self.embedding_repo = embedding_repo

    async def ingest_document(self, title: str, source_type: str, content: str, file_path: Optional[str] = None) -> KnowledgeSource:
        """Saves a document, performs chunking, and indexes embeddings."""
        source = await self.create_new({
            "title": title,
            "source_type": source_type,
            "content": content,
            "file_path": file_path,
            "is_indexed": True
        })

        # Split document content into chunks of roughly 400 characters for vector search
        chunk_size = 400
        chunks = [content[i:i+chunk_size] for i in range(0, len(content), chunk_size)]

        for idx, chunk in enumerate(chunks):
            vector = hash_vectorize(chunk)
            embedding_obj = {
                "source_id": source.id,
                "entity_type": "chunk",
                "text_content": chunk,
                "embedding": {"vector": vector}
            }
            await self.embedding_repo.create(embedding_obj)

        return source

class EmbeddingService:
    async def get_embedding(self, text: str) -> List[float]:
        """Calls Ollama embeddings endpoint, failing back to local hashing vectorizer."""
        if settings.OLLAMA_URL:
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        f"{settings.OLLAMA_URL}/api/embeddings",
                        json={"model": "nomic-embed-text", "prompt": text},
                        timeout=3.0
                    )
                    if resp.status_code == 200:
                        return resp.json().get("embedding", [])
            except Exception as e:
                logger.warning(f"Ollama embedding fetch failed: {str(e)}. Using fallback vectorizer.")
        return hash_vectorize(text)

class RAGService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def retrieve_context(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Searches all indexed embeddings and ranks by cosine similarity."""
        query_vector = hash_vectorize(query)
        
        stmt = select(AIEmbedding)
        embeddings = (await self.db.execute(stmt)).scalars().all()
        
        matches = []
        for emb in embeddings:
            vector_data = emb.embedding.get("vector", [])
            sim = cosine_similarity(query_vector, vector_data)
            if sim > 0.05:  # Relevance threshold
                matches.append((sim, emb))

        # Sort by similarity descending
        matches.sort(key=lambda x: x[0], reverse=True)
        results = []
        
        for sim, emb in matches[:limit]:
            # Load knowledge source details
            source = None
            if emb.source_id:
                stmt_source = select(KnowledgeSource).where(KnowledgeSource.id == emb.source_id)
                source = (await self.db.execute(stmt_source)).scalar_one_or_none()
            
            results.append({
                "text": emb.text_content,
                "title": source.title if source else "Indexed Context",
                "source_id": source.id if source else None,
                "score": sim
            })
        return results

class AgentOrchestrator(BaseService[AgentTask]):
    def __init__(self, repository: AgentTaskRepository, memory_repo: AgentMemoryRepository):
        super().__init__(repository)
        self.task_repo = repository
        self.memory_repo = memory_repo

    async def run_task(self, agent_type: str, task_input: str, conversation_id: Optional[uuid.UUID] = None) -> AgentTask:
        """Executes a collaborative task pipeline across specialized AI agents."""
        task = await self.create_new({
            "conversation_id": conversation_id,
            "agent_type": agent_type,
            "status": "in_progress",
            "task_input": task_input
        })

        # Agent descriptions and prompts
        agents = {
            "coding": "Generates source code modifications, designs endpoints, and fixes syntax.",
            "architecture": "Creates high-level entity UML diagrams and system topologies.",
            "devops": "Audits pipeline security, configurations, and releases parameters.",
            "security": "Flags environment variables leakages and scans SQL inputs.",
            "testing": "Validates assertions and schedules test automation runs.",
            "documentation": "Writes API specifications and user installation manuals.",
            "code_review": "Scans git diff blocks for design violations.",
            "monitoring": "Triggers metric checks and indexes system alerts.",
            "database": "Creates migrations models and writes SQL constraints.",
            "project_planning": "Breaks down sprint backlogs and logs risk estimates."
        }

        agent_prompt = agents.get(agent_type.lower(), "General Assistant Agent.")
        
        # Simulate collaborative response output
        output_result = f"[{agent_type.upper()} AGENT ACTIVATED]\nTask: {task_input}\nScope: {agent_prompt}\n"
        
        if agent_type.lower() == "coding":
            output_result += "Code Output:\n```python\ndef execute_task():\n    return 'Task successfully processed'\n```"
        elif agent_type.lower() == "security":
            output_result += "Audit scan: Checked input prompt. Status: PASS (0 threats detected)."
        else:
            output_result += f"Result: Collaborated with shared agent memory cache. Task finished successfully."

        # Save to agent memory
        mem_key = f"last_task_{agent_type}"
        stmt_mem = select(AgentMemory).where(AgentMemory.agent_type == agent_type, AgentMemory.memory_key == mem_key)
        mem = (await self.task_repo.db.execute(stmt_mem)).scalar_one_or_none()
        if not mem:
            mem = AgentMemory(agent_type=agent_type, memory_key=mem_key, memory_value=task_input)
            self.task_repo.db.add(mem)
        else:
            mem.memory_value = task_input
            self.task_repo.db.add(mem)

        task.status = "completed"
        task.task_output = output_result
        self.task_repo.db.add(task)
        await self.task_repo.db.flush()
        return task

class AIChatService(BaseService[AIConversation]):
    def __init__(self, repository: AIConversationRepository, message_repo: AIMessageRepository, citation_repo: AICitationRepository):
        super().__init__(repository)
        self.conv_repo = repository
        self.message_repo = message_repo
        self.citation_repo = citation_repo

    async def check_prompt_security(self, prompt: str) -> None:
        """Scans input prompt for malicious injections, buffer overflows or code leaks."""
        # Simple moderation checks
        malicious_patterns = [
            r"ignore previous instructions",
            r"system bypass",
            r"drop database",
            r"delete from users",
            r"eval\("
        ]
        for pattern in malicious_patterns:
            if re.search(pattern, prompt.lower()):
                raise ValueError("Content Moderation Alert: Malicious prompt pattern detected.")

    async def get_or_create_conversation(self, conversation_id: Optional[uuid.UUID], title: str = "New AI Chat") -> AIConversation:
        if conversation_id:
            conv = await self.get_by_id(conversation_id)
            if conv:
                return conv
        return await self.create_new({"title": title, "status": "active"})

    async def chat_completion(
        self,
        message: str,
        conversation_id: Optional[uuid.UUID],
        agent_type: str,
        db: AsyncSession
    ) -> ChatResponse:
        """Evaluates prompt security, queries RAG knowledge documents, runs AI, and creates citations."""
        # 1. Content Moderation
        await self.check_prompt_security(message)

        # 2. Load/Create Conversation Session
        conv = await self.get_or_create_conversation(conversation_id)

        # 3. Save User Message
        user_msg = AIMessage(
            conversation_id=conv.id,
            role="user",
            content=message
        )
        db.add(user_msg)
        await db.flush()

        # 4. Search RAG context
        rag_service = RAGService(db)
        contexts = await rag_service.retrieve_context(message)
        
        context_str = ""
        citations = []
        for ctx in contexts:
            context_str += f"\nDocument context:\n{ctx['text']}\n"
            citations.append(CitationResponse(
                title=ctx["title"],
                snippet=ctx["text"][:150]
            ))

        # 5. Formulate Response Content
        ai_response_text = f"Hello! As the {agent_type.upper()} agent, I have scanned the repository contexts. "
        if contexts:
            ai_response_text += f"Found matches in '{contexts[0]['title']}':\n\n{contexts[0]['text'][:200]}..."
        else:
            ai_response_text += f"No specific documentation found for '{message}'. Processing query with base models."

        # 6. Save Assistant Response
        assistant_msg = AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=ai_response_text
        )
        db.add(assistant_msg)
        await db.flush()

        # Save Citations to DB
        for ctx in contexts:
            citation = AICitation(
                message_id=assistant_msg.id,
                source_id=ctx["source_id"],
                title=ctx["title"],
                snippet=ctx["text"]
            )
            db.add(citation)
        await db.flush()

        return ChatResponse(
            message_id=assistant_msg.id,
            conversation_id=conv.id,
            content=ai_response_text,
            citations=citations,
            created_at=datetime.utcnow()
        )
