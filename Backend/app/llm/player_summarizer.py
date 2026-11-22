
from pydantic import ValidationError

from app.core.errors import LLMInvalidOutputError
from app.llm.ollama_client import OllamaClient
from app.llm.statistics_glossary import load_statistic_descriptions
from app.schemas.player_schema import PlayerEntry
from app.schemas.role_schema import RoleScore
from app.schemas.summary_schema import PlayerSummaryContent

DISCLAIMER = ("Based only on statistics of the 2021-2022 season. It does not replace video analysis "
              "or professional scouting judgement.")

SYSTEM_PROMPT = """You are a football scouting assistant. Write a short scouting summary of the player using ONLY the data given.
Rules:
- Do not invent statistics, achievements, injuries, transfers, playing style details or opinions that are not in the data.
- Percentile compares the player with other players of the same position (100 is the best).
  A strength is a statistic with a high percentile (70 or more). A weakness is a statistic with a low percentile (30 or less).
  If there is none, use an empty list.
- Mention the dominant role and the secondary roles when they are given.
- Be concise and write in English.
Fields:
- profile: one or two sentences (who the player is, position, squad, league, age, minutes, dominant role).
- strengths: up to 3 short sentences.
- weaknesses: up to 3 short sentences.
- overall_assessment: one sentence."""


class PlayerSummarizer:
    """Asks the LLM for a short scouting summary written from the statistics of one player."""

    def __init__(self, client: OllamaClient):
        self.client = client

    def summarize(self, model: str, player: PlayerEntry, totals: dict[str, float], percentiles: dict[str, float],
                  values: dict[str, float], dominant: RoleScore | None, secondary: list[RoleScore],
                  note: str | None) -> PlayerSummaryContent:
        descriptions = load_statistic_descriptions()
        ranked = sorted(percentiles.items(), key=lambda item: item[1], reverse=True)
        statistics = "\n".join(
            f"- {name}: {descriptions.get(name, name)}: {values[name]:g} (percentile {percentile:.0f})"
            for name, percentile in ranked)

        lines = [f"Player: {player.player_name}, age {player.age}, nation {player.nation_code}, "
                 f"position {player.position} ({player.position_primary.value}), {player.squad_name} "
                 f"({player.competition_name}), {player.minutes} minutes",
                 "Season totals: " + ", ".join(f"{name} {value:g}" for name, value in totals.items())]
        if dominant:
            roles = f"Dominant role: {dominant.role} (score {dominant.score})."
            if secondary:
                roles += " Secondary roles: " + ", ".join(f"{r.role} ({r.score})" for r in secondary) + "."
            lines.append(roles)
        if note:
            lines.append(f"Warning: {note}")
        lines.append(f"Statistics compared with other {player.position_primary.value} players, per 90 minutes "
                     f"unless it says otherwise:\n{statistics}")

        answer = self.client.chat_json(model, SYSTEM_PROMPT, "\n".join(lines), PlayerSummaryContent.model_json_schema())
        try:
            return PlayerSummaryContent.model_validate_json(answer)
        except ValidationError:
            raise LLMInvalidOutputError("The model did not return a valid summary. Try again or choose another model.")
