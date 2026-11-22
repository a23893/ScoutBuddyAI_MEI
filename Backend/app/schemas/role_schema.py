from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.player_schema import PlayerEntry


class RoleScore(BaseModel):
    role: str
    score: float = Field(description="Weighted percentile score from 0 to 100")


class PlayerRolesResponse(BaseModel):
    player: PlayerEntry
    status: Literal["ok", "insufficient_data"]
    message: str | None = None
    dominant_role: RoleScore | None = None
    secondary_roles: list[RoleScore] = Field(default_factory=list, description="Other roles with a high score")
    roles: list[RoleScore] = Field(default_factory=list, description="All roles of the position, best first")


class SimilarRolePlayer(PlayerEntry):
    rank: int
    role_score: float
    distance: float = Field(description="Distance between the role percentiles (0 to 100 scale), lower is more similar")


class SimilarByRoleResponse(BaseModel):
    reference: PlayerEntry
    role: str
    reference_role_score: float
    similar_players: list[SimilarRolePlayer]
