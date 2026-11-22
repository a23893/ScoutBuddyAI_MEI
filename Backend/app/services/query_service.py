import time

from app.core.config import settings
from app.core.errors import LLMUnavailableError
from app.llm.ollama_client import resolve_model
from app.llm.query_parser import QueryParser, ReferenceData
from app.llm.result_summarizer import ResultSummarizer
from app.llm.statistics_glossary import load_statistic_descriptions
from app.schemas.ai_query_schema import (
    AiParseResponse, AiQueryRequest, AiQueryResponse, ParsedQuery, QueryResultPlayer,
)
from app.schemas.player_schema import PlayerEntry, Position
from app.services.player_service import PlayerService
from app.services.role_service import RoleService
from app.services.similarity_service import SimilarityService

# Similarity and role searches fetch this many candidates before the filters are applied.
CANDIDATE_POOL = 300


class QueryService:
    """Understands a user message with the LLM, searches the players and summarizes what was found."""

    def __init__(self, player_service: PlayerService, similarity_service: SimilarityService,
                 role_service: RoleService, parser: QueryParser, summarizer: ResultSummarizer):
        self.player_service = player_service
        self.similarity_service = similarity_service
        self.role_service = role_service
        self.parser = parser
        self.summarizer = summarizer

    def parse(self, request: AiQueryRequest) -> AiParseResponse:
        """Only ask the LLM for the structured query, nothing is searched."""
        model = resolve_model(request.model)
        descriptions = load_statistic_descriptions()
        reference = ReferenceData(
            self.player_service.get_competition_names(), self.player_service.get_squad_names(),
            self.player_service.get_nation_codes(),
            {name: descriptions.get(name, "") for name in self.player_service.get_statistic_names()})
        started = time.perf_counter()
        parsed = self.parser.parse(request.message, request.query_type, model, reference)
        return AiParseResponse(message=request.message, model=model,
                               seconds=round(time.perf_counter() - started, 1), parsed_query=parsed)

    def run(self, request: AiQueryRequest) -> AiQueryResponse:
        """Parse the message, search the players and summarize them. The LLM never decides what runs."""
        parsed_response = self.parse(request)
        parsed = parsed_response.parsed_query
        # Rankings and numeric conditions on per 90 statistics are noisy for players with few minutes.
        if parsed.query_type == "FILTER" and (parsed.statistics or parsed.sort_by) and parsed.min_minutes is None:
            parsed = parsed.model_copy(update={"min_minutes": settings.min_training_minutes})

        if parsed.query_type == "FILTER":
            reference, results, role = None, self._filter_players(parsed), parsed.role
        else:
            reference, results, role = self._similar_players(parsed)
        interpretation = describe(parsed, reference, role)
        summary = self._summarize(request, parsed_response.model, interpretation, reference, results)
        return AiQueryResponse(**parsed_response.model_dump(), reference=reference, results=results,
                               interpretation=interpretation, summary=summary)

    def _summarize(self, request: AiQueryRequest, model: str, interpretation: str,
                   reference: PlayerEntry | None, results: list[QueryResultPlayer]) -> str | None:
        if not request.summarize:
            return None
        if not results:
            return "No players matched this search."
        try:
            return self.summarizer.summarize(model, request.message, interpretation, reference, results)
        except LLMUnavailableError:
            return None  # the players are still returned

    def _filter_players(self, parsed: ParsedQuery) -> list[QueryResultPlayer]:
        allowed = self.player_service.find_entries_with_statistics(parsed.statistics) if parsed.statistics else None
        if parsed.role:  # best players of the role, then the other conditions are applied
            ranked = self.role_service.top_players_for_role(parsed.role, parsed.position, CANDIDATE_POOL)
            entries = self.player_service.get_entries([player_squad_id for player_squad_id, _ in ranked])
            found = [(entries[player_squad_id], score) for player_squad_id, score in ranked
                     if matches(entries[player_squad_id], parsed, allowed)][:parsed.limit]
            return [QueryResultPlayer(**entry.model_dump(), rank=rank, role_score=round(score, 1))
                    for rank, (entry, score) in enumerate(found, start=1)]

        page = self.player_service.list_players(
            1, parsed.limit, position=Position(parsed.position) if parsed.position else None,
            competition=parsed.competition, squad=parsed.squad, nation=parsed.nation, min_age=parsed.min_age,
            max_age=parsed.max_age, min_minutes=parsed.min_minutes, sort_by_minutes=True,
            statistics=parsed.statistics, sort_by=parsed.sort_by)
        return [QueryResultPlayer(**entry.model_dump(), rank=rank) for rank, entry in enumerate(page.items, start=1)]

    def _similar_players(self, parsed: ParsedQuery) -> tuple[PlayerEntry, list[QueryResultPlayer], str | None]:
        player_id = self.player_service.resolve_player_id(parsed.reference_player)
        size = CANDIDATE_POOL if has_conditions(parsed) else parsed.limit

        use_role = parsed.query_type == "ROLE_SIMILARITY" or (parsed.query_type == "HYBRID_SEARCH" and parsed.role)
        if use_role:
            found = self.role_service.find_similar_players(player_id, None, parsed.role, size)
            role = found.role
        else:
            found = self.similarity_service.find_similar_players(player_id, None, size)
            role = None

        allowed = self.player_service.find_entries_with_statistics(parsed.statistics) if parsed.statistics else None
        players = [p for p in found.similar_players if matches(p, parsed, allowed)][:parsed.limit]
        results = [QueryResultPlayer(**{**p.model_dump(), "rank": rank}) for rank, p in enumerate(players, start=1)]
        return found.reference, results, role


def has_conditions(parsed: ParsedQuery) -> bool:
    """True if the results of a similarity search have to be filtered (a role or sort_by does not filter)."""
    return bool(parsed.statistics) or any(value is not None for value in (
        parsed.position, parsed.competition, parsed.squad, parsed.nation,
        parsed.min_age, parsed.max_age, parsed.min_minutes))


def matches(player: PlayerEntry, parsed: ParsedQuery, allowed: set[tuple[str, str]] | None) -> bool:
    """True if the player fulfils every condition. allowed holds the (player_id, squad_id) that pass the statistics."""
    return ((parsed.position is None or player.position_primary.value == parsed.position)
            and (parsed.competition is None or player.competition_name == parsed.competition)
            and (parsed.squad is None or player.squad_name == parsed.squad)
            and (parsed.nation is None or player.nation_code == parsed.nation)
            and (parsed.min_age is None or player.age >= parsed.min_age)
            and (parsed.max_age is None or player.age <= parsed.max_age)
            and (parsed.min_minutes is None or player.minutes >= parsed.min_minutes)
            and (allowed is None or (player.player_id, player.squad_id) in allowed))


def describe(parsed: ParsedQuery, reference: PlayerEntry | None, role: str | None) -> str:
    """One sentence that says what was searched, built from the query (not written by the LLM)."""
    conditions = []
    if parsed.position:
        conditions.append(f"position {parsed.position}")
    if parsed.competition:
        conditions.append(f"league {parsed.competition}")
    if parsed.squad:
        conditions.append(f"squad {parsed.squad}")
    if parsed.nation:
        conditions.append(f"nation {parsed.nation}")
    if parsed.min_age and parsed.max_age:
        conditions.append(f"age {parsed.min_age} to {parsed.max_age}")
    elif parsed.min_age:
        conditions.append(f"age {parsed.min_age} or older")
    elif parsed.max_age:
        conditions.append(f"age {parsed.max_age} or younger")
    conditions += [f"{c.statistic} {c.operator} {c.value:g}" for c in parsed.statistics]
    if parsed.min_minutes:
        conditions.append(f"at least {parsed.min_minutes} minutes")
    extra = f" Conditions: {', '.join(conditions)}." if conditions else ""

    if parsed.query_type == "FILTER":
        if role:
            ranking = f"best {role} players"
        elif parsed.sort_by:
            ranking = f"players ranked by {parsed.sort_by}"
        else:
            ranking = "players with the most minutes first"
        return f"Searched for {ranking}.{extra}"
    name = f"{reference.player_name} ({reference.squad_name})"
    if role:
        return f"Searched for players with a similar {role} role to {name}.{extra}"
    return f"Searched for players with statistics similar to {name}.{extra}"
