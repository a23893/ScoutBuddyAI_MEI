from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

# Columns of bd_ml that describe the player. Every other column is a statistic used by the model.
CONTEXT_COLUMNS = [
    "player_squad_id", "player_id", "player_name", "squad_name", "competition_name",
    "pos_primary", "pos_secondary", "age", "minutes", "nineties",
]


@dataclass
class PositionIndex:
    """Scaler and k-NN index for the players of one position (GK, DF, MF or FW)."""

    scaler: StandardScaler
    neighbors: NearestNeighbors
    player_squad_ids: np.ndarray
    player_ids: np.ndarray


class StatisticalSimilarityModel:
    """Finds players with similar statistics using k-nearest neighbors.

    Players are only compared with players of the same primary position.
    The statistics are standardized (mean 0, standard deviation 1) so that metrics
    with large values do not dominate, and neighbors are ranked by euclidean distance.
    """

    def __init__(self, feature_names: list[str], min_minutes: int, indexes: dict[str, PositionIndex]):
        self.feature_names = feature_names
        self.min_minutes = min_minutes
        self.indexes = indexes

    @classmethod
    def train(cls, data: pd.DataFrame, min_minutes: int) -> "StatisticalSimilarityModel":
        feature_names = [column for column in data.columns if column not in CONTEXT_COLUMNS]
        eligible = data[data["minutes"] >= min_minutes]
        if eligible[feature_names].isna().any().any():
            raise ValueError("The training data has missing values.")

        indexes = {}
        for position, players in eligible.groupby("pos_primary"):
            values = players[feature_names].to_numpy()
            scaler = StandardScaler().fit(values)
            neighbors = NearestNeighbors(metric="euclidean").fit(scaler.transform(values))
            indexes[position] = PositionIndex(
                scaler=scaler,
                neighbors=neighbors,
                player_squad_ids=players["player_squad_id"].to_numpy(),
                player_ids=players["player_id"].to_numpy(),
            )
        return cls(feature_names, min_minutes, indexes)

    def find_similar(self, position: str, features: list[float], exclude_player_id: str,
                     limit: int) -> list[tuple[str, float]]:
        """Return (player_squad_id, distance) of the closest players, closest first.

        The reference player is left out. Its features are scaled with the same scaler
        used in training, so it does not need to be one of the training players.
        """
        index = self.indexes[position]
        scaled = index.scaler.transform(np.array([features]))
        # Ask for 2 extra neighbors: the reference player may appear once per squad.
        count = min(limit + 2, len(index.player_ids))
        distances, positions = index.neighbors.kneighbors(scaled, n_neighbors=count)

        results = []
        for distance, i in zip(distances[0], positions[0]):
            if index.player_ids[i] != exclude_player_id:
                results.append((str(index.player_squad_ids[i]), float(distance)))
        return results[:limit]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path: Path) -> "StatisticalSimilarityModel | None":
        """Load a trained model, or return None if it was not trained yet."""
        if not path.exists():
            return None
        return joblib.load(path)
