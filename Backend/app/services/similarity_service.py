from app.core.errors import ModelNotTrainedError, NotFoundError
from app.ml.statistical_similarity import StatisticalSimilarityModel
from app.schemas.similarity_schema import SimilarPlayer, SimilarPlayersResponse
from app.services.player_service import PlayerService


class SimilarityService:
    def __init__(self, player_service: PlayerService, model: StatisticalSimilarityModel | None):
        self.player_service = player_service
        self.model = model

    def find_similar_players_by_name(self, name: str, squad_id: str | None, limit: int) -> SimilarPlayersResponse:
        return self.find_similar_players(self.player_service.resolve_player_id(name), squad_id, limit)

    def find_similar_players(self, player_id: str, squad_id: str | None, limit: int) -> SimilarPlayersResponse:
        if self.model is None:
            raise ModelNotTrainedError("The similarity model is not trained. Run: python -m app.ml.train_models")

        player_squad_id, reference = self.player_service.get_entry(player_id, squad_id)
        position = reference.position_primary.value
        if position not in self.model.indexes:
            raise NotFoundError(f"The similarity model has no players with position {position}")

        # The reference statistics come from the database, in the same order as the model features.
        values = self.player_service.get_statistic_values(player_squad_id, self.model.feature_names)
        features = [values[name] for name in self.model.feature_names]

        neighbors = self.model.find_similar(position, features, reference.player_id, limit)
        entries = self.player_service.get_entries([player_squad_id for player_squad_id, _ in neighbors])
        similar_players = [
            SimilarPlayer(**entries[neighbor_id].model_dump(), rank=rank, distance=round(distance, 3))
            for rank, (neighbor_id, distance) in enumerate(neighbors, start=1)
        ]
        return SimilarPlayersResponse(reference=reference, similar_players=similar_players)
