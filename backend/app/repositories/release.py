from sqlalchemy.orm import Session
from app.models.agile import Release
from .base import BaseRepository

class ReleaseRepository(BaseRepository):
    """Repository for Release entity"""
    model = Release

    def __init__(self, db: Session):
        super().__init__(db)
