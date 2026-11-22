from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.schemas.role_schema import PlayerRolesResponse, SimilarByRoleResponse
from app.services.player_service import PlayerService
from app.services.role_service import RoleService

router = APIRouter(prefix="/api/players", tags=["Roles"])

SQUAD_ID = Query(None, description="Squad to use, default is the one with most minutes")
ROLE = Query(None, description="Role name, e.g. Playmaker. Default is the dominant role of the player")
LIMIT = Query(settings.default_similar_limit, ge=1, le=50)


def get_role_service(request: Request, db: Session = Depends(get_db)) -> RoleService:
    return RoleService(PlayerService(db), request.app.state.role_model)


# The by-name routes come first. They are the same as the player_id ones, the player is found by name.
@router.get("/by-name/{name}/roles", response_model=PlayerRolesResponse, summary="Player roles, found by name")
def get_player_roles_by_name(name: str, squad_id: str | None = SQUAD_ID,
                             service: RoleService = Depends(get_role_service)) -> PlayerRolesResponse:
    return service.get_player_roles_by_name(name, squad_id)


@router.get("/by-name/{name}/similar/roles", response_model=SimilarByRoleResponse,
            summary="Players with a similar role, reference found by name")
def get_similar_by_role_by_name(name: str, squad_id: str | None = SQUAD_ID, role: str | None = ROLE,
                                limit: int = LIMIT,
                                service: RoleService = Depends(get_role_service)) -> SimilarByRoleResponse:
    return service.find_similar_players_by_name(name, squad_id, role, limit)


@router.get("/{player_id}/roles", response_model=PlayerRolesResponse, summary="Player roles")
def get_player_roles(player_id: str, squad_id: str | None = SQUAD_ID,
                     service: RoleService = Depends(get_role_service)) -> PlayerRolesResponse:
    """Weighted percentile score of every role of the player position, with the dominant and secondary roles."""
    return service.get_player_roles(player_id, squad_id)


@router.get("/{player_id}/similar/roles", response_model=SimilarByRoleResponse, summary="Players with a similar role")
def get_similar_by_role(player_id: str, squad_id: str | None = SQUAD_ID, role: str | None = ROLE,
                        limit: int = LIMIT,
                        service: RoleService = Depends(get_role_service)) -> SimilarByRoleResponse:
    """Players with a high score in the role, closest to the reference player in the statistics of that role."""
    return service.find_similar_players(player_id, squad_id, role, limit)
