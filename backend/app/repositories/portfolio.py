from uuid import UUID
from sqlalchemy.orm import Session

from app.models.agile import Portfolio
from app.repositories.base import BaseRepository

class PortfolioRepository(BaseRepository):
    model = Portfolio

    def __init__(self, db: Session):
        super().__init__(db)
