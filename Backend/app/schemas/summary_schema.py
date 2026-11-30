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


class PlayerComparisonContent(BaseModel):
    """What the LLM writes when it compares two players. This is also the JSON schema given to the LLM."""

    overview: str = Field(description="One or two sentences that introduce both players")
    player_a_advantages: list[str] = Field(
        description="Where the first player is better, supported by the statistics, empty if there is nothing")
    player_b_advantages: list[str] = Field(
        description="Where the second player is better, supported by the statistics, empty if there is nothing")
    verdict: str = Field(description="One or two sentences on how the two players differ")


class ComparedPlayer(BaseModel):
    player: PlayerEntry
    dominant_role: RoleScore | None = Field(None, description="From the role model, not written by the LLM")
    secondary_roles: list[RoleScore] = Field(default_factory=list)
    note: str | None = Field(None, description="Warning, e.g. the player has few minutes")


class PlayerComparisonResponse(BaseModel):
    player_a: ComparedPlayer
    player_b: ComparedPlayer
    model: str
    seconds: float
    comparison: PlayerComparisonContent
    disclaimer: str
