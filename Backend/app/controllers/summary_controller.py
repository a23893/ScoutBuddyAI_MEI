from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.controllers.ai_controller import get_ollama_client
from app.database.connection import get_db
from app.llm.ollama_client import OllamaClient
from app.schemas.summary_schema import PlayerComparisonResponse, PlayerSummaryResponse
from app.services.player_service import PlayerService
from app.services.player_summary_service import PlayerSummaryService
from app.services.role_service import RoleService

router = APIRouter(prefix="/api/players", tags=["Player Summary"])

SQUAD_ID = Query(None, description="Squad to use, default is the one with most minutes")
MODEL = Query(None, description="LLM to use: qwen3, gemma3 or llama3.2. Default is OLLAMA_MODEL from the .env")


def get_summary_service(request: Request, db: Session = Depends(get_db),
                        client: OllamaClient = Depends(get_ollama_client)) -> PlayerSummaryService:
    player_service = PlayerService(db)
    return PlayerSummaryService(player_service, RoleService(player_service, request.app.state.role_model), client)


# The by-name route comes first. It is the same as the player_id one, the player is found by name.
@router.get("/by-name/{name}/summary", response_model=PlayerSummaryResponse,
            summary="AI scouting summary of a player, found by name")
def get_player_summary_by_name(name: str, squad_id: str | None = SQUAD_ID, model: str | None = MODEL,
                               service: PlayerSummaryService = Depends(get_summary_service)) -> PlayerSummaryResponse:
    return service.get_summary_by_name(name, squad_id, model)


@router.get("/{player_id}/summary", response_model=PlayerSummaryResponse, summary="AI scouting summary of a player")
def get_player_summary(player_id: str, squad_id: str | None = SQUAD_ID, model: str | None = MODEL,
                       service: PlayerSummaryService = Depends(get_summary_service)) -> PlayerSummaryResponse:
    """A short scouting summary written by the local LLM from the statistics and roles of the player.

    It does not use the similarity models. The LLM only sees the data of this player and must not invent anything.
    """
    return service.get_summary(player_id, squad_id, model)


comparison_router = APIRouter(prefix="/api/comparison", tags=["Player Summary"])


@comparison_router.get("/summary", response_model=PlayerComparisonResponse,
                       summary="AI scouting comparison of two players")
def get_comparison_summary(player_a: str = Query(..., description="Id of the first player"),
                           player_b: str = Query(..., description="Id of the second player"),
                           squad_a: str | None = Query(None, description="Squad of the first player, default is the "
                                                                         "one with most minutes"),
                           squad_b: str | None = Query(None, description="Squad of the second player, default is the "
                                                                         "one with most minutes"),
                           model: str | None = MODEL,
                           service: PlayerSummaryService = Depends(get_summary_service)) -> PlayerComparisonResponse:
    """A short comparison written by the local LLM from the statistics and roles of the two players.

    The LLM only sees the data of these two players and must not invent anything.
    """
    return service.get_comparison(player_a, squad_a, player_b, squad_b, model)
