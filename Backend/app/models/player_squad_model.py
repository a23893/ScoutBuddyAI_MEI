from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class PlayerSquad(Base):
    """A player at one squad: position, age and playing time. A player who moved has two rows."""

    __tablename__ = "player_squad"

    player_squad_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("player.player_id"))
    squad_id: Mapped[str] = mapped_column(ForeignKey("squad.squad_id"))
    pos_raw: Mapped[str] = mapped_column(String(4))
    pos_primary: Mapped[str] = mapped_column(String(2))
    pos_secondary: Mapped[str | None] = mapped_column(String(2))
    age: Mapped[int]
    matches_played: Mapped[int]
    starts: Mapped[int]
    minutes: Mapped[int]
    nineties: Mapped[Decimal] = mapped_column(Numeric(4, 1))
