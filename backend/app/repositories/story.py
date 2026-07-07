from sqlalchemy.orm import Session
from app.models.agile import Story
from .base import BaseRepository

class StoryRepository(BaseRepository):
    """Repository for Story entity"""
    model = Story

    def __init__(self, db: Session):
        super().__init__(db)
