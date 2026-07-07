from sqlalchemy.orm import Session
from app.models.agile import Task
from .base import BaseRepository

class TaskRepository(BaseRepository):
    """Repository for Task entity"""
    model = Task

    def __init__(self, db: Session):
        super().__init__(db)
