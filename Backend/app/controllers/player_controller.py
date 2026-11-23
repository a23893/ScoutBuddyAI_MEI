from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.percentile_schema import PlayerPercentilesResponse
from app.schemas.player_schema import PlayerDetail, PlayerListResponse, PlayerStatistics, Position
from app.services.player_service import PlayerService

router = APIRouter(prefix="/api/players", tags=["Players"])


def get_player_service(db: Session = Depends(get_db)) -> PlayerService:
    return PlayerService(db)


@router.get("", response_model=PlayerListResponse, summary="List and search players")
def list_players(
    search: str | None = Query(None, description="Part of the player name, accents are ignored"),
    position: Position | None = Query(None, description="First or second position of the player"),
    competition: str | None = Query(None, description="League name, e.g. Premier League"),
    squad: str | None = Query(None, description="Squad name, e.g. Arsenal"),
    nation: str | None = Query(None, description="Nation code, e.g. POR"),
    min_age: int | None = Query(None, ge=0),
    max_age: int | None = Query(None, ge=0),
    min_minutes: int | None = Query(None, ge=0),
    sort_by: str | None = Query(None, description="Sort by player_name, squad_name, competition_name, nation_code, "
                                "pos_primary, pos_secondary, age, minutes, matches_played, starts or any statistic"),
    sort_dir: Literal["asc", "desc"] = Query("asc", description="Used with sort_by"),
    statistics: list[str] = Query([], description="Statistics to add to every item, repeat the parameter"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: PlayerService = Depends(get_player_service),
) -> PlayerListResponse:
    """One item per player and squad, so a player who changed squad appears twice. Sorted by name by default."""
    return service.list_players(page, page_size, search, position, competition, squad, nation,
                                min_age, max_age, min_minutes, sort_by=sort_by, descending=sort_dir == "desc",
                                include_statistics=statistics)


# The by-name routes come first so that they are never read as a player_id.
@router.get("/by-name/{name}", response_model=PlayerDetail, summary="Player details, found by name")
def get_player_by_name(name: str, service: PlayerService = Depends(get_player_service)) -> PlayerDetail:
    """Accents are ignored. Returns 409 with the candidates if the name matches more than one player."""
    return service.get_player_by_name(name)


@router.get("/by-name/{name}/statistics", response_model=PlayerStatistics,
            summary="Player statistics, found by name")
def get_player_statistics_by_name(
    name: str,
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    service: PlayerService = Depends(get_player_service),
) -> PlayerStatistics:
    return service.get_statistics_by_name(name, squad_id)


@router.get("/by-name/{name}/percentiles", response_model=PlayerPercentilesResponse,
            summary="Statistic percentiles, found by name")
def get_percentiles_by_name(
    name: str,
    statistics: list[str] = Query(..., description="Statistic names, repeat the parameter for each one"),
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    position: Position | None = Query(None, description="Compare with this position, default is the primary one"),
    service: PlayerService = Depends(get_player_service),
) -> PlayerPercentilesResponse:
    return service.get_percentiles_by_name(name, squad_id, statistics, position)


@router.get("/{player_id}", response_model=PlayerDetail, summary="Player details")
def get_player(player_id: str, service: PlayerService = Depends(get_player_service)) -> PlayerDetail:
    return service.get_player(player_id)


@router.get("/{player_id}/statistics", response_model=PlayerStatistics, summary="Player statistics")
def get_player_statistics(
    player_id: str,
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    service: PlayerService = Depends(get_player_service),
) -> PlayerStatistics:
    return service.get_statistics(player_id, squad_id)


@router.get("/{player_id}/percentiles", response_model=PlayerPercentilesResponse,
            summary="Percentile of the player in some statistics")
def get_player_percentiles(
    player_id: str,
    statistics: list[str] = Query(..., description="Statistic names, repeat the parameter for each one"),
    squad_id: str | None = Query(None, description="Squad to use, default is the one with most minutes"),
    position: Position | None = Query(None, description="Compare with this position, default is the primary one"),
    service: PlayerService = Depends(get_player_service),
) -> PlayerPercentilesResponse:
    """0 to 100 compared with the players of a position (600+ minutes). Used for radar charts."""
    return service.get_percentiles(player_id, squad_id, statistics, position)
