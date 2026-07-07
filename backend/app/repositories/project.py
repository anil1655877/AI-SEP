from sqlalchemy.orm import Session
from app.models.agile import Project
from .base import BaseRepository

class ProjectRepository(BaseRepository):
    " Repository for Project entity
    model = Project

    def __init__(self, db: Session):
        super().__init__(db)
