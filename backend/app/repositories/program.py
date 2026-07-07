from sqlalchemy.orm import Session
from app.models.agile import Program
from .base import BaseRepository

class ProgramRepository(BaseRepository):
    """Repository for Program entity"""
    model = Program

    def __init__(self, db: Session):
        super().__init__(db)
