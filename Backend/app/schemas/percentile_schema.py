from pydantic import BaseModel, Field

from app.schemas.player_schema import PlayerEntry


class StatisticPercentile(BaseModel):
    value: float
    percentile: float = Field(description="0 to 100, how many players of the same position are below this value")


class PlayerPercentilesResponse(BaseModel):
    player: PlayerEntry
    reference_group: str = Field(description="Who the player is compared with")
    reference_size: int
    percentiles: dict[str, StatisticPercentile]
