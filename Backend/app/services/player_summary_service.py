import time

from app.core.errors import InvalidRequestError
from app.llm.ollama_client import OllamaClient, resolve_model
from app.llm.player_summarizer import DISCLAIMER, ComparedPlayerData, PlayerComparator, PlayerSummarizer
from app.schemas.summary_schema import ComparedPlayer, PlayerComparisonResponse, PlayerSummaryResponse
from app.services.player_service import PlayerService
from app.services.role_service import RoleService

TOTALS = ["goals", "assists", "crd_y", "crd_r"]


class PlayerSummaryService:
    """Short scouting texts written by the LLM from the statistics and roles of one player, or of two players.

    It does not use the similarity models.
    """

    def __init__(self, player_service: PlayerService, role_service: RoleService, client: OllamaClient):
        self.player_service = player_service
        self.role_service = role_service
        self.summarizer = PlayerSummarizer(client)
        self.comparator = PlayerComparator(client)

    def get_summary(self, player_id: str, squad_id: str | None, model_name: str | None) -> PlayerSummaryResponse:
        model = resolve_model(model_name)
        _, data = self._collect(player_id, squad_id)

        started = time.perf_counter()
        summary = self.summarizer.summarize(model, data.player, data.totals, data.percentiles, data.values,
                                            data.dominant, data.secondary, data.note)
        return PlayerSummaryResponse(
            player=data.player, model=model, seconds=round(time.perf_counter() - started, 1), summary=summary,
            dominant_role=data.dominant, secondary_roles=data.secondary, note=data.note, disclaimer=DISCLAIMER)

    def get_summary_by_name(self, name: str, squad_id: str | None, model_name: str | None) -> PlayerSummaryResponse:
        return self.get_summary(self.player_service.resolve_player_id(name), squad_id, model_name)

    def get_comparison(self, player_a: str, squad_a: str | None, player_b: str, squad_b: str | None,
                       model_name: str | None) -> PlayerComparisonResponse:
        """A short comparison of two players written by the LLM from their statistics and roles."""
        model = resolve_model(model_name)
        a_id, a = self._collect(player_a, squad_a)
        b_id, b = self._collect(player_b, squad_b)
        if a_id == b_id:
            raise InvalidRequestError("Choose two different players (or two squads of the same player) to compare.")

        # Each player also needs the values of the statistics of the other position, to compare them side by side.
        names = list(dict.fromkeys([*a.percentiles, *b.percentiles]))
        a.values = self.player_service.get_statistic_values(a_id, names)
        b.values = self.player_service.get_statistic_values(b_id, names)

        started = time.perf_counter()
        comparison = self.comparator.compare(model, a, b)
        return PlayerComparisonResponse(
            player_a=self._compared(a), player_b=self._compared(b), model=model,
            seconds=round(time.perf_counter() - started, 1), comparison=comparison, disclaimer=DISCLAIMER)

    def _collect(self, player_id: str, squad_id: str | None) -> tuple[str, ComparedPlayerData]:
        """(player_squad_id, everything the LLM receives about one player)."""
        player_squad_id, player = self.player_service.get_entry(player_id, squad_id)
        roles = self.role_service.get_player_roles(player_id, squad_id)
        note = roles.message if roles.status == "insufficient_data" else None
        if note:
            note += " The statistics are less reliable and there is no dominant role."

        percentiles = self.role_service.get_percentiles(player_squad_id, player.position_primary.value)
        return player_squad_id, ComparedPlayerData(
            player=player, totals=self.player_service.get_statistic_values(player_squad_id, TOTALS),
            percentiles=percentiles, values=self.player_service.get_statistic_values(player_squad_id, list(percentiles)),
            dominant=roles.dominant_role, secondary=roles.secondary_roles, note=note)

    @staticmethod
    def _compared(data: ComparedPlayerData) -> ComparedPlayer:
        return ComparedPlayer(player=data.player, dominant_role=data.dominant, secondary_roles=data.secondary,
                              note=data.note)
