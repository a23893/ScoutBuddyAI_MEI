from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.schemas.similarity_schema import SimilarPlayersResponse
from app.services.player_service import PlayerService
from app.services.similarity_service import SimilarityService

router = APIRouter(prefix="/api/players", tags=["Similarity"])


def get_similarity_service(request: Request, db: Session = Depends(get_db)) -> SimilarityService:
    return SimilarityService(PlayerService(db), request.app.state.similarity_model)


@router.get("/by-name/{name}/similar/statistics", response_model=SimilarPlayersResponse,
            summary="Players with similar statistics, reference found by name")
def get_similar_players_by_name(
    name: str,
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    limit: int = Query(settings.default_similar_limit, ge=1, le=50),
    service: SimilarityService = Depends(get_similarity_service),
) -> SimilarPlayersResponse:
    """Returns 409 with the candidates if the name matches more than one player."""
    return service.find_similar_players_by_name(name, squad_id, limit)


@router.get("/{player_id}/similar/statistics", response_model=SimilarPlayersResponse,
            summary="Players with similar statistics")
def get_similar_players(
    player_id: str,
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    limit: int = Query(settings.default_similar_limit, ge=1, le=50),
    service: SimilarityService = Depends(get_similarity_service),
) -> SimilarPlayersResponse:
    """K-nearest neighbors on the standardized statistics, only among players of the same primary position."""
    return service.find_similar_players(player_id, squad_id, limit)
