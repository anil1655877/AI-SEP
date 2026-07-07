from sqlalchemy.orm import Session
from app.models.agile import Feature
from .base import BaseRepository

class FeatureRepository(BaseRepository):
    """Repository for Feature entity"""
    model = Feature

    def __init__(self, db: Session):
        super().__init__(db)
