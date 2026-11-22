import time

from app.llm.ollama_client import OllamaClient, resolve_model
from app.llm.player_summarizer import DISCLAIMER, PlayerSummarizer
from app.schemas.summary_schema import PlayerSummaryResponse
from app.services.player_service import PlayerService
from app.services.role_service import RoleService

TOTALS = ["goals", "assists", "crd_y", "crd_r"]


class PlayerSummaryService:
    """A short scouting summary written by the LLM from the statistics and roles of one player.

    It does not use the similarity models.
    """

    def __init__(self, player_service: PlayerService, role_service: RoleService, client: OllamaClient):
        self.player_service = player_service
        self.role_service = role_service
        self.summarizer = PlayerSummarizer(client)

    def get_summary(self, player_id: str, squad_id: str | None, model_name: str | None) -> PlayerSummaryResponse:
        model = resolve_model(model_name)
        player_squad_id, player = self.player_service.get_entry(player_id, squad_id)
        roles = self.role_service.get_player_roles(player_id, squad_id)
        note = roles.message if roles.status == "insufficient_data" else None
        if note:
            note += " The statistics are less reliable and there is no dominant role."

        percentiles = self.role_service.get_percentiles(player_squad_id, player.position_primary.value)
        values = self.player_service.get_statistic_values(player_squad_id, list(percentiles))
        totals = self.player_service.get_statistic_values(player_squad_id, TOTALS)

        started = time.perf_counter()
        summary = self.summarizer.summarize(model, player, totals, percentiles, values,
                                            roles.dominant_role, roles.secondary_roles, note)
        return PlayerSummaryResponse(
            player=player, model=model, seconds=round(time.perf_counter() - started, 1), summary=summary,
            dominant_role=roles.dominant_role, secondary_roles=roles.secondary_roles, note=note,
            disclaimer=DISCLAIMER)

    def get_summary_by_name(self, name: str, squad_id: str | None, model_name: str | None) -> PlayerSummaryResponse:
        return self.get_summary(self.player_service.resolve_player_id(name), squad_id, model_name)
