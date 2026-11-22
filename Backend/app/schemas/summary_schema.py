from pydantic import BaseModel, Field

from app.schemas.player_schema import PlayerEntry
from app.schemas.role_schema import RoleScore


class PlayerSummaryContent(BaseModel):
    """What the LLM writes. This is also the JSON schema given to the LLM."""

    profile: str = Field(description="One or two sentences about who the player is")
    strengths: list[str] = Field(description="Strengths supported by the statistics, empty if there are none")
    weaknesses: list[str] = Field(description="Weaknesses supported by the statistics, empty if there are none")
    overall_assessment: str = Field(description="One sentence overall assessment")


class PlayerSummaryResponse(BaseModel):
    player: PlayerEntry
    model: str
    seconds: float
    summary: PlayerSummaryContent
    dominant_role: RoleScore | None = Field(None, description="From the role model, not written by the LLM")
    secondary_roles: list[RoleScore] = Field(default_factory=list)
    note: str | None = Field(None, description="Warning, e.g. the player has few minutes")
    disclaimer: str
