from sqlalchemy.orm import Session
from app.models.agile import Backlog
from .base import BaseRepository

class BacklogRepository(BaseRepository):
    """Repository for Backlog entity"""
    model = Backlog

    def __init__(self, db: Session):
        super().__init__(db)
