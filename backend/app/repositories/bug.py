from sqlalchemy.orm import Session
from app.models.agile import Issue as Bug
from .base import BaseRepository

class BugRepository(BaseRepository):
    """Repository for Bug entity (Issue with type='Bug')"""
    model = Bug

    def __init__(self, db: Session):
        super().__init__(db)
