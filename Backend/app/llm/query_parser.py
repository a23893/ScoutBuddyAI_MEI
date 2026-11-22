import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.core.errors import InvalidRequestError, LLMInvalidOutputError
from app.core.text import search_key
from app.llm.ollama_client import OllamaClient
from app.ml.role_definitions import ROLE_DEFINITIONS
from app.schemas.ai_query_schema import ParsedQuery, QueryType

EXAMPLES = [
    ("Italian defenders under 23 in Serie A",
     {"query_type": "FILTER", "position": "DF", "competition": "Serie A", "nation": "ITA", "max_age": 23}),
    ("French forwards over 30",
     {"query_type": "FILTER", "position": "FW", "nation": "FRA", "min_age": 30}),
    ("Arsenal midfielders aged 20 to 25",
     {"query_type": "FILTER", "position": "MF", "squad": "Arsenal", "min_age": 20, "max_age": 25}),
    ("Strikers with at least 15 goals",
     {"query_type": "FILTER", "position": "FW", "statistics": [{"statistic": "goals", "operator": ">=", "value": 15}]}),
    ("Best tacklers in La Liga", {"query_type": "FILTER", "competition": "La Liga", "sort_by": "tkl_won_per90"}),
    ("Best target men in Serie A",
     {"query_type": "FILTER", "role": "Target Man", "position": "FW", "competition": "Serie A"}),
    ("Players similar to Declan Rice", {"query_type": "STATISTICAL_SIMILARITY", "reference_player": "Declan Rice"}),
    ("Who has the same role as Kimmich?", {"query_type": "ROLE_SIMILARITY", "reference_player": "Kimmich"}),
    ("5 players like Pedri but under 21 in the Premier League",
     {"query_type": "HYBRID_SEARCH", "reference_player": "Pedri", "competition": "Premier League",
      "max_age": 21, "limit": 5}),
]

ROLE_HINTS = {
    "Ball Playing Keeper": "goalkeeper good with his feet", "Traditional Defender": "clears and intercepts",
    "Offensive Defender": "attacking full-back, crosses", "Ball Playing Defender": "passes out from the back",
    "Ball Progressor": "carries the ball forward", "Aerial Stopper": "wins headers, clears",
    "Destroyer": "ball winner, tackles and intercepts", "Playmaker": "creates chances, key passes",
    "Dribbler": "beats players on the dribble", "Deep-Lying Playmaker": "controls the game from deep",
    "Attacking Midfielder": "creates and shoots in the final third", "Box-to-Box": "covers the whole pitch",
    "Goal Scorer": "finishes chances", "Target Man": "big striker, wins headers",
    "Pressing Forward": "presses defenders high up",
}

INSTRUCTIONS = """You turn a football scouting request into JSON. Answer with JSON only.

Query types:
- FILTER: the user describes the player wanted (position, age, league, club, nationality, minutes, statistics, or a role). No reference player.
- STATISTICAL_SIMILARITY: the user wants players similar to a named player, with no extra conditions.
- ROLE_SIMILARITY: the user wants players with the same role or playing style as a named player.
- HYBRID_SEARCH: the user wants players similar to a named player AND gives extra conditions (age, league, club, nationality...).

Fields. Set a field only if the user clearly says it, otherwise null (or [] for statistics). Never guess:
- reference_player: the player name exactly as written by the user.
- role: only if the user asks for a playing style or role. One of the roles below.
- position: GK (goalkeeper), DF (defender, centre-back, full-back), MF (midfielder), FW (forward, striker, winger).
- competition: one of the leagues below.
- squad: one of the squads below.
- nation: three letter code of the nationality (POR, ESP, ENG, FRA, GER, ITA, BRA, ARG...).
- max_age: the oldest age allowed. Use it for "under N", "younger than N", "N or younger", "U21".
- min_age: the youngest age allowed. Use it for "over N", "older than N", "N or older".
- min_minutes: only if the user talks about minutes played.
- statistics: numbers the user states, as statistic + operator (>= or <=) + value. "at least 15 goals" is goals >= 15,
  "more than 0.5 goals per 90" is goals_per90 >= 0.5. Use only statistic names from the list below. Names ending in
  _per90 are per 90 minutes. A name without suffix is a season total, and only some statistics have one.
- sort_by: the statistic to rank the players by when the user asks for the best, most or top at something
  ("best tacklers" is tkl_won_per90). Use a _per90 name.
- limit: how many players the user wants, 10 if not said.
Use role for a playing style ("creative playmaker", "ball winner"). Use statistics and sort_by for explicit numbers
or "best at X"."""


@dataclass
class ReferenceData:
    """The values the database knows, so the LLM and the validation only use real ones."""

    competitions: list[str]
    squads: list[str]
    nations: set[str]
    statistics: dict[str, str] = field(default_factory=dict)  # statistic name -> description


def build_system_prompt(reference: ReferenceData) -> str:
    roles = "\n".join(
        f"- {position}: " + "; ".join(f"{role} ({ROLE_HINTS[role]})" for role in position_roles)
        for position, position_roles in ROLE_DEFINITIONS.items())
    statistics = "\n".join(f"- {name}: {description}" for name, description in reference.statistics.items())
    # The examples show every field, like the answer the model has to write.
    examples = "\n".join(
        f"Request: {text}\nJSON: {json.dumps(ParsedQuery(**answer).model_dump(mode='json'))}"
        for text, answer in EXAMPLES)
    return (f"{INSTRUCTIONS}\n\nRoles by position:\n{roles}\n\nLeagues: {', '.join(reference.competitions)}\n\n"
            f"Squads: {', '.join(reference.squads)}\n\nStatistics (name: meaning):\n{statistics}\n\n"
            f"Examples:\n{examples}")


def build_json_schema(reference: ReferenceData) -> dict:
    """The JSON schema of ParsedQuery given to Ollama.

    References are inlined because Ollama stops answering when the schema has $ref, and the
    statistic names are listed so the model can only choose real ones.
    """
    schema = ParsedQuery.model_json_schema()
    schema = _inline_references(schema, schema.pop("$defs", {}))
    names = sorted(reference.statistics)
    if names:
        schema["properties"]["statistics"]["items"]["properties"]["statistic"]["enum"] = names
        schema["properties"]["sort_by"]["anyOf"][0]["enum"] = names
    return schema


def _inline_references(node, definitions):
    if isinstance(node, dict):
        if "$ref" in node:
            return _inline_references(definitions[node["$ref"].split("/")[-1]], definitions)
        return {key: _inline_references(value, definitions) for key, value in node.items()}
    if isinstance(node, list):
        return [_inline_references(item, definitions) for item in node]
    return node


def _match(value: str, options: list[str], label: str) -> str:
    """Find the real value that the LLM meant, ignoring case and accents."""
    key = search_key(value)
    for option in options:
        if search_key(option) == key:
            return option
    partial = [option for option in options if key in search_key(option) or search_key(option) in key]
    if len(partial) == 1:
        return partial[0]
    raise LLMInvalidOutputError(f"The model returned an unknown {label}: '{value}'. Nothing was executed.")


def check_query(parsed: ParsedQuery, reference: ReferenceData) -> ParsedQuery:
    """Replace the LLM values by real ones from the database, or refuse the query."""
    if parsed.competition:
        parsed.competition = _match(parsed.competition, reference.competitions, "league")
    if parsed.squad:
        parsed.squad = _match(parsed.squad, reference.squads, "squad")
    if parsed.nation:
        parsed.nation = parsed.nation.upper()
        if parsed.nation not in reference.nations:
            raise LLMInvalidOutputError(f"The model returned an unknown nation code: '{parsed.nation}'.")
    if parsed.role:
        all_roles = sorted({role for roles in ROLE_DEFINITIONS.values() for role in roles})
        parsed.role = _match(parsed.role, all_roles, "role")
        if parsed.position and parsed.role not in ROLE_DEFINITIONS[parsed.position]:
            raise InvalidRequestError(f"'{parsed.role}' is not a role of {parsed.position}. "
                                      f"{parsed.position} roles: {', '.join(ROLE_DEFINITIONS[parsed.position])}")
    if parsed.sort_by and parsed.sort_by not in reference.statistics:
        raise LLMInvalidOutputError(f"The model returned an unknown statistic: '{parsed.sort_by}'.")
    conditions = []
    for condition in parsed.statistics:
        if condition.statistic not in reference.statistics:
            raise LLMInvalidOutputError(f"The model returned an unknown statistic: '{condition.statistic}'.")
        is_always_true = condition.operator == ">=" and condition.value <= 0  # small models add these as filler
        if not is_always_true and condition not in conditions:
            conditions.append(condition)
    parsed.statistics = conditions
    if parsed.min_age and parsed.max_age and parsed.min_age > parsed.max_age:
        raise InvalidRequestError("The minimum age is higher than the maximum age.")

    if parsed.query_type != "FILTER" and not parsed.reference_player:
        raise InvalidRequestError("Which player should the search be based on? Mention a player name.")
    if parsed.query_type == "FILTER" and not parsed.has_filters():
        raise InvalidRequestError("I found no condition to search for (position, age, league, club, nation or "
                                  "role). Describe the player you are looking for.")
    return parsed


class QueryParser:
    """Turns a user message into a validated ParsedQuery using a local LLM."""

    def __init__(self, client: OllamaClient):
        self.client = client

    def parse(self, message: str, query_type: QueryType | None, model: str, reference: ReferenceData) -> ParsedQuery:
        user_message = f"Request: {message}"
        if query_type:
            user_message += f"\nUse query_type {query_type}."
        answer = self.client.chat_json(model, build_system_prompt(reference), user_message,
                                       build_json_schema(reference))
        try:
            parsed = ParsedQuery.model_validate_json(answer)
        except ValidationError:
            raise LLMInvalidOutputError("The model did not return a valid query, nothing was executed. "
                                        "Try again or choose another model.")
        if query_type:
            parsed.query_type = query_type  # a type chosen by the user always wins
        return check_query(parsed, reference)
