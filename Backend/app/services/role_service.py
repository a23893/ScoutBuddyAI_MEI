from app.core.config import settings
from app.core.errors import InvalidRequestError, ModelNotTrainedError
from app.ml.player_roles import PlayerRoleModel
from app.ml.role_definitions import ROLE_DEFINITIONS
from app.schemas.role_schema import PlayerRolesResponse, RoleScore, SimilarByRoleResponse, SimilarRolePlayer
from app.services.player_service import PlayerService


class RoleService:
    def __init__(self, player_service: PlayerService, model: PlayerRoleModel | None):
        self.player_service = player_service
        self.model = model

    def get_player_roles(self, player_id: str, squad_id: str | None) -> PlayerRolesResponse:
        model = self._trained_model()
        player_squad_id, player = self.player_service.get_entry(player_id, squad_id)
        if player.minutes < model.min_minutes:
            return PlayerRolesResponse(
                player=player, status="insufficient_data",
                message=f"Roles need at least {model.min_minutes} minutes, the player has {player.minutes}.")

        position = player.position_primary.value
        scores = model.score_roles(position, self.get_percentiles(player_squad_id, position))
        roles = [RoleScore(role=role, score=round(score, 1))
                 for role, score in sorted(scores.items(), key=lambda item: item[1], reverse=True)]
        secondary = [r for r in roles[1:] if r.score >= settings.role_secondary_min_score]
        return PlayerRolesResponse(player=player, status="ok", dominant_role=roles[0],
                                   secondary_roles=secondary, roles=roles)

    def get_player_roles_by_name(self, name: str, squad_id: str | None) -> PlayerRolesResponse:
        return self.get_player_roles(self.player_service.resolve_player_id(name), squad_id)

    def find_similar_players(self, player_id: str, squad_id: str | None, role: str | None,
                             limit: int) -> SimilarByRoleResponse:
        """Players with a similar profile in a role. Without a role, the dominant role of the player is used."""
        model = self._trained_model()
        player_squad_id, reference = self.player_service.get_entry(player_id, squad_id)
        position = reference.position_primary.value

        if role is None:
            dominant = self.get_player_roles(player_id, squad_id).dominant_role
            if dominant is None:
                raise InvalidRequestError(
                    f"{reference.player_name} has too few minutes to have a dominant role, choose a role.")
            role = dominant.role
        role = self._match_role(role, position)

        percentiles = self.get_percentiles(player_squad_id, position)
        reference_score = model.score_roles(position, percentiles)[role]
        neighbors = model.find_similar(position, role, percentiles, reference.player_id, limit,
                                       settings.role_similarity_min_score)
        entries = self.player_service.get_entries([neighbor_id for neighbor_id, _, _ in neighbors])
        similar_players = [
            SimilarRolePlayer(**entries[neighbor_id].model_dump(), rank=rank,
                              role_score=round(score, 1), distance=round(distance, 1))
            for rank, (neighbor_id, distance, score) in enumerate(neighbors, start=1)
        ]
        return SimilarByRoleResponse(reference=reference, role=role, reference_role_score=round(reference_score, 1),
                                     similar_players=similar_players)

    def find_similar_players_by_name(self, name: str, squad_id: str | None, role: str | None,
                                     limit: int) -> SimilarByRoleResponse:
        return self.find_similar_players(self.player_service.resolve_player_id(name), squad_id, role, limit)

    def top_players_for_role(self, role: str, position: str | None, pool: int) -> list[tuple[str, float]]:
        """Best players of a role as (player_squad_id, score). Without a position, every position with the role."""
        positions = [position] if position else list(ROLE_DEFINITIONS)
        return self._trained_model().top_players(role, positions, pool)

    def _trained_model(self) -> PlayerRoleModel:
        if self.model is None:
            raise ModelNotTrainedError("The player role model is not trained. Run: python -m app.ml.train_models")
        return self.model

    def get_percentiles(self, player_squad_id: str, position: str) -> dict[str, float]:
        """Percentile (0 to 100) of the player in every statistic used by the roles of the position."""
        model = self._trained_model()
        values = self.player_service.get_statistic_values(player_squad_id, model.statistics_for(position))
        return model.player_percentiles(position, values)

    @staticmethod
    def _match_role(role: str, position: str) -> str:
        """Find the role of the position by name, ignoring upper and lower case."""
        roles = list(ROLE_DEFINITIONS[position])
        for candidate in roles:
            if candidate.lower() == role.lower():
                return candidate
        raise InvalidRequestError(f"'{role}' is not a {position} role. Available roles: {', '.join(roles)}")
