from sqlalchemy.orm import Session
from app.models.agile import Issue
from .base import BaseRepository

class IssueRepository(BaseRepository):
    """Repository for generic Issue entity (includes Epic, Feature, Story, Task, Bug)"""
    model = Issue

    def __init__(self, db: Session):
        super().__init__(db)
