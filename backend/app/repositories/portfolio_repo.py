from sqlalchemy.orm import Session
from app.models.agile import Portfolio
from .base import BaseRepository

class PortfolioRepository(BaseRepository):
    """Repository for Portfolio entity"""
    model = Portfolio

    def __init__(self, db: Session):
        super().__init__(db)
