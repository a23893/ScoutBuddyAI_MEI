from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Competition(Base):
    __tablename__ = "competition"

    competition_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    competition_name: Mapped[str] = mapped_column(String(50))
