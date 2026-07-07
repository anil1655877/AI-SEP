from app.repositories.base import BaseRepository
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

class AIConversationRepository(BaseRepository):
    model = AIConversation

class AIMessageRepository(BaseRepository):
    model = AIMessage

class AIPromptRepository(BaseRepository):
    model = AIPrompt

class AIEmbeddingRepository(BaseRepository):
    model = AIEmbedding

class VectorMetadataRepository(BaseRepository):
    model = VectorMetadata

class AgentTaskRepository(BaseRepository):
    model = AgentTask

class AgentMemoryRepository(BaseRepository):
    model = AgentMemory

class KnowledgeSourceRepository(BaseRepository):
    model = KnowledgeSource

class AICitationRepository(BaseRepository):
    model = AICitation
