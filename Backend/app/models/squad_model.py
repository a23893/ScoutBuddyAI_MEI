from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Squad(Base):
    __tablename__ = "squad"

    squad_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    squad_name: Mapped[str] = mapped_column(String(100))
    competition_id: Mapped[str] = mapped_column(ForeignKey("competition.competition_id"))
