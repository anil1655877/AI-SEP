from sqlalchemy.orm import Session
from app.models.agile import Epic
from .base import BaseRepository

class EpicRepository(BaseRepository):
    """Repository for Epic entity"""
    model = Epic

    def __init__(self, db: Session):
        super().__init__(db)
