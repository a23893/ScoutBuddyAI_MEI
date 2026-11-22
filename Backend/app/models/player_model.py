from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Player(Base):
    __tablename__ = "player"

    player_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    player_name: Mapped[str] = mapped_column(String(150))
    player_name_search: Mapped[str] = mapped_column(String(150))
    nation_code: Mapped[str] = mapped_column(String(3))
    birth_year: Mapped[int]
