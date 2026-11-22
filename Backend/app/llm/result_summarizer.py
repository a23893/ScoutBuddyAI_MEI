from pydantic import BaseModel, ValidationError

from app.core.errors import LLMInvalidOutputError
from app.llm.ollama_client import OllamaClient
from app.schemas.ai_query_schema import QueryResultPlayer
from app.schemas.player_schema import PlayerEntry


class ResultSummary(BaseModel):
    summary: str


SYSTEM_PROMPT = """You are a football scouting assistant. Summarize the search results in 2 or 3 short sentences.
Use only the data given. Do not invent statistics, teams, achievements or opinions.
Only mention a value if it appears in the list of players. Mention the most relevant players by name and what they
have in common (position, league, age).
Answer with JSON: {"summary": "..."}"""

DISTANCE_HELP = "\ndistance is how statistically different a player is from the reference player (lower is more similar)."
ROLE_SCORE_HELP = "\nrole_score goes from 0 to 100 (higher means a better fit for the role)."


class ResultSummarizer:
    """Asks the LLM for a short summary of the players found by a search."""

    def __init__(self, client: OllamaClient):
        self.client = client

    def summarize(self, model: str, message: str, interpretation: str, reference: PlayerEntry | None,
                  results: list[QueryResultPlayer]) -> str:
        lines = []
        for player in results:
            line = (f"{player.rank}. {player.player_name} | {player.squad_name} | {player.competition_name} | "
                    f"position {player.position} | age {player.age} | {player.minutes} minutes")
            if player.distance is not None:
                line += f" | distance {player.distance}"
            if player.role_score is not None:
                line += f" | role_score {player.role_score}"
            lines.append(line)

        user_message = f"User request: {message}\nSearch done: {interpretation}\n"
        if reference:
            user_message += f"Reference player: {reference.player_name} ({reference.squad_name}, {reference.position})\n"
        user_message += "Players found:\n" + "\n".join(lines)
        # Structured output, so the model writes only the summary (no visible reasoning).
        # Only explain the values that exist, otherwise small models invent them.
        prompt = SYSTEM_PROMPT
        if any(player.distance is not None for player in results):
            prompt += DISTANCE_HELP
        if any(player.role_score is not None for player in results):
            prompt += ROLE_SCORE_HELP
        answer = self.client.chat_json(model, prompt, user_message, ResultSummary.model_json_schema())
        try:
            return ResultSummary.model_validate_json(answer).summary.strip()
        except ValidationError:
            raise LLMInvalidOutputError("The model did not return a valid summary.")
