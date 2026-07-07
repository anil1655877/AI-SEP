from sqlalchemy.orm import Session
from app.models.agile import Sprint
from .base import BaseRepository

class SprintRepository(BaseRepository):
    """Repository for Sprint entity"""
    model = Sprint

    def __init__(self, db: Session):
        super().__init__(db)
