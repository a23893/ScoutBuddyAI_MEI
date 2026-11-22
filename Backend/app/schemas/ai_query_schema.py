from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.player_schema import PlayerEntry

QueryType = Literal["FILTER", "STATISTICAL_SIMILARITY", "ROLE_SIMILARITY", "HYBRID_SEARCH"]


class StatCondition(BaseModel):
    """A numeric condition on one statistic, e.g. goals >= 15 or tkl_won_per90 >= 2."""

    statistic: str = Field(description="Name of a statistic of the player_stats table")
    operator: Literal[">=", "<="]
    value: float


class ParsedQuery(BaseModel):
    """What the LLM understood from the user message. This is also the JSON schema given to the LLM.

    The LLM never writes SQL or ids: it only fills these fields, and the backend validates them.
    """

    query_type: QueryType
    reference_player: str | None = Field(None, description="Name of the player the user wants similar players to")
    role: str | None = Field(None, description="Football role, e.g. Playmaker")
    position: Literal["GK", "DF", "MF", "FW"] | None = None
    competition: str | None = Field(None, description="League name")
    squad: str | None = Field(None, description="Squad name")
    nation: str | None = Field(None, description="Three letter nation code, e.g. POR")
    min_age: int | None = Field(None, ge=15, le=45)
    max_age: int | None = Field(None, ge=15, le=45)
    min_minutes: int | None = Field(None, ge=0)
    statistics: list[StatCondition] = Field(default_factory=list, description="Numeric conditions on statistics")
    sort_by: str | None = Field(None, description="Statistic to rank the players by, highest first")
    limit: int = Field(10, ge=1, le=50, description="How many players the user wants")

    def has_filters(self) -> bool:
        """True if the user gave at least one condition (a role counts as a condition)."""
        return any(value is not None for value in (
            self.role, self.position, self.competition, self.squad, self.nation,
            self.min_age, self.max_age, self.min_minutes, self.sort_by)) or bool(self.statistics)

    @field_validator("*", mode="before")
    @classmethod
    def blank_text_is_none(cls, value, info):
        """Small models sometimes write an empty string or the word null instead of null."""
        if isinstance(value, str) and value.strip().lower() in ("", "null", "none", "n/a"):
            return None
        if value is None and info.field_name == "statistics":
            return []
        return value


class AiQueryRequest(BaseModel):
    message: str = Field(min_length=3, max_length=500, description="What the user is looking for")
    query_type: QueryType | None = Field(
        None, description="Leave empty to let the LLM choose the query type (automatic), or force one (manual)")
    model: str | None = Field(
        None, description="LLM to use: qwen3, gemma3 or llama3.2. Default is OLLAMA_MODEL from the .env")
    summarize: bool = Field(True, description="Only for /query: ask the LLM for a short summary of the players found")


class AiParseResponse(BaseModel):
    message: str
    model: str
    seconds: float
    parsed_query: ParsedQuery


class QueryResultPlayer(PlayerEntry):
    rank: int
    distance: float | None = Field(None, description="Only for similarity searches, lower is more similar")
    role_score: float | None = Field(None, description="Only when a role is used, from 0 to 100")


class AiQueryResponse(AiParseResponse):
    interpretation: str = Field(description="One sentence saying what was searched")
    summary: str | None = Field(None, description="Short LLM summary of the players found, empty if turned off")
    reference: PlayerEntry | None = None
    results: list[QueryResultPlayer]


class LLMModelStatus(BaseModel):
    alias: str
    name: str
    installed: bool
    loaded: bool = Field(description="Currently in memory, so the next answer is fast")


class LLMHealthResponse(BaseModel):
    ollama_reachable: bool
    ollama_url: str
    ollama_version: str | None = None
    default_model: str
    models: list[LLMModelStatus]
    error: str | None = None
