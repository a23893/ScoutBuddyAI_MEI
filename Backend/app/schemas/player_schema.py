from enum import Enum

from pydantic import BaseModel, Field


class Position(str, Enum):
    GK = "GK"
    DF = "DF"
    MF = "MF"
    FW = "FW"


class PlayerEntry(BaseModel):
    """A player at one squad. A player who changed squad has one entry per squad."""

    player_id: str
    player_name: str
    nation_code: str
    birth_year: int
    squad_id: str
    squad_name: str
    competition_name: str
    position: str = Field(description="Position as in the dataset, e.g. MFFW (MF first, FW second)")
    position_primary: Position
    age: int
    minutes: int


class PlayerListItem(PlayerEntry):
    """A player of the list, with the statistics that were asked for (empty if none)."""

    statistics: dict[str, float] = Field(default_factory=dict)


class PlayerListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[PlayerListItem]


class PlayerSquadInfo(BaseModel):
    squad_id: str
    squad_name: str
    competition_name: str
    position: str
    position_primary: Position
    position_secondary: Position | None
    age: int
    matches_played: int
    starts: int
    minutes: int
    nineties: float


class PlayerDetail(BaseModel):
    player_id: str
    player_name: str
    nation_code: str
    birth_year: int
    squads: list[PlayerSquadInfo] = Field(description="One item per squad the player played for, most minutes first")


class PlayerStatistics(BaseModel):
    player_id: str
    player_name: str
    squad_id: str
    squad_name: str
    competition_name: str
    minutes: int
    statistics: dict[str, float] = Field(
        description="Column name to value. Columns ending in _per90 are per 90 minutes, _pct are "
                    "percentages, columns without suffix (goals, assists...) are season totals. "
                    "See Data/colunas.md.")
