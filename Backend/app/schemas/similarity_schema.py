from pydantic import BaseModel, Field

from app.schemas.player_schema import PlayerEntry


class SimilarPlayer(PlayerEntry):
    rank: int
    distance: float = Field(description="Distance in the standardized statistics space, lower means more similar")


class SimilarPlayersResponse(BaseModel):
    reference: PlayerEntry
    similar_players: list[SimilarPlayer]
