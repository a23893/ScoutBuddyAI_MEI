from dataclasses import dataclass

from pydantic import ValidationError

from app.core.errors import LLMInvalidOutputError
from app.llm.ollama_client import OllamaClient
from app.llm.statistics_glossary import load_statistic_descriptions
from app.schemas.player_schema import PlayerEntry
from app.schemas.role_schema import RoleScore
from app.schemas.summary_schema import PlayerComparisonContent, PlayerSummaryContent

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

        lines = [f"Player: {describe_player(player)}"]
        lines += describe_context(totals, dominant, secondary, note)
        lines.append(f"Statistics compared with other {player.position_primary.value} players, per 90 minutes "
                     f"unless it says otherwise:\n{statistics}")

        answer = self.client.chat_json(model, SYSTEM_PROMPT, "\n".join(lines), PlayerSummaryContent.model_json_schema())
        try:
            return PlayerSummaryContent.model_validate_json(answer)
        except ValidationError:
            raise LLMInvalidOutputError("The model did not return a valid summary. Try again or choose another model.")


COMPARISON_PROMPT = """You are a football scouting assistant. Compare two players (A and B) using ONLY the data given.
Rules:
- Do not invent statistics, achievements, injuries, transfers, playing style details or opinions that are not in the data.
- Percentile compares a player with other players of his own position (100 is the best).
  If the two players have different positions, their percentiles are against different groups: compare the values.
- An advantage is a statistic where one player is clearly better than the other. Lower is better only for
  statistics that count mistakes (for example cards, errors, dispossessed, miscontrols, goals against).
- Mention the dominant role of each player when it is given.
- Always write the names of the players, never "Player A" or "Player B". Be concise and write in English.
Fields:
- overview: one or two sentences that introduce both players (position, squad, league, age, minutes, dominant role).
- player_a_advantages: up to 3 short sentences about where player A is better than player B.
- player_b_advantages: up to 3 short sentences about where player B is better than player A.
- verdict: one or two sentences on how the players differ and which profile each one offers."""


@dataclass
class ComparedPlayerData:
    """The data of one of the two players that the LLM receives."""

    player: PlayerEntry
    totals: dict[str, float]
    percentiles: dict[str, float]
    values: dict[str, float]
    dominant: RoleScore | None
    secondary: list[RoleScore]
    note: str | None


class PlayerComparator:
    """Asks the LLM for a short comparison written from the statistics of two players."""

    def __init__(self, client: OllamaClient):
        self.client = client

    def compare(self, model: str, a: ComparedPlayerData, b: ComparedPlayerData) -> PlayerComparisonContent:
        descriptions = load_statistic_descriptions()

        def gap(name: str) -> float:
            if name in a.percentiles and name in b.percentiles:
                return abs(a.percentiles[name] - b.percentiles[name])
            return -1.0

        # Statistics of both positions, the largest differences first, so the LLM sees them first.
        names = sorted(dict.fromkeys([*a.percentiles, *b.percentiles]), key=gap, reverse=True)
        statistics = "\n".join(
            f"- {name}: {descriptions.get(name, name)}: A {_value(a, name)} | B {_value(b, name)}" for name in names)

        lines = []
        for label, data in (("A", a), ("B", b)):
            lines.append(f"Player {label}: {describe_player(data.player)}")
            lines += describe_context(data.totals, data.dominant, data.secondary, data.note)
        positions = f"A with other {a.player.position_primary.value} players, B with other " \
                    f"{b.player.position_primary.value} players"
        lines.append(f"Statistics per 90 minutes unless it says otherwise. Percentile compares {positions}:\n"
                     f"{statistics}")

        answer = self.client.chat_json(model, COMPARISON_PROMPT, "\n".join(lines),
                                       PlayerComparisonContent.model_json_schema())
        try:
            return PlayerComparisonContent.model_validate_json(answer)
        except ValidationError:
            raise LLMInvalidOutputError(
                "The model did not return a valid comparison. Try again or choose another model.")


def describe_player(player: PlayerEntry) -> str:
    return (f"{player.player_name}, age {player.age}, nation {player.nation_code}, "
            f"position {player.position} ({player.position_primary.value}), {player.squad_name} "
            f"({player.competition_name}), {player.minutes} minutes")


def describe_context(totals: dict[str, float], dominant: RoleScore | None, secondary: list[RoleScore],
                     note: str | None) -> list[str]:
    """Season totals, roles and the warning of one player."""
    lines = ["Season totals: " + ", ".join(f"{name} {value:g}" for name, value in totals.items())]
    if dominant:
        roles = f"Dominant role: {dominant.role} (score {dominant.score})."
        if secondary:
            roles += " Secondary roles: " + ", ".join(f"{r.role} ({r.score})" for r in secondary) + "."
        lines.append(roles)
    if note:
        lines.append(f"Warning: {note}")
    return lines


def _value(data: ComparedPlayerData, name: str) -> str:
    if name in data.percentiles:
        return f"{data.values[name]:g} (percentile {data.percentiles[name]:.0f})"
    return f"{data.values[name]:g}"
