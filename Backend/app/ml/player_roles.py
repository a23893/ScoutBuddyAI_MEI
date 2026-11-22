from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from app.ml.role_definitions import ROLE_DEFINITIONS


def percentile_rank(sorted_values: np.ndarray, value):
    """Percentile (0 to 100) of a value among the reference values. Ties get the middle rank."""
    below = np.searchsorted(sorted_values, value, side="left")
    up_to = np.searchsorted(sorted_values, value, side="right")
    return (below + up_to) / 2 / len(sorted_values) * 100


@dataclass
class PositionReference:
    """The players of one position (with enough minutes) that percentiles are measured against."""

    statistics: list[str]
    sorted_values: dict[str, np.ndarray]  # statistic -> sorted values of the reference players
    percentiles: np.ndarray               # one row per reference player, one column per statistic
    player_squad_ids: np.ndarray
    player_ids: np.ndarray


class PlayerRoleModel:
    """Scores football roles with weighted percentiles.

    1. A statistic is turned into a percentile among players of the same primary position.
    2. The score of a role is the weighted sum of the percentiles of its statistics (0 to 100).
    Players similar in a role are the ones whose role percentiles are closest to the reference player.
    """

    def __init__(self, min_minutes: int, references: dict[str, PositionReference]):
        self.min_minutes = min_minutes
        self.references = references

    @classmethod
    def train(cls, data: pd.DataFrame, min_minutes: int) -> "PlayerRoleModel":
        eligible = data[data["minutes"] >= min_minutes]
        references = {}
        for position, roles in ROLE_DEFINITIONS.items():
            statistics = sorted({name for weights in roles.values() for name in weights})
            missing = [name for name in statistics if name not in data.columns]
            if missing:
                raise ValueError(f"Statistics used by the {position} roles are missing in the data: {missing}")

            players = eligible[eligible["pos_primary"] == position]
            sorted_values = {name: np.sort(players[name].to_numpy()) for name in statistics}
            percentiles = np.column_stack(
                [percentile_rank(sorted_values[name], players[name].to_numpy()) for name in statistics])
            references[position] = PositionReference(
                statistics=statistics, sorted_values=sorted_values, percentiles=percentiles,
                player_squad_ids=players["player_squad_id"].to_numpy(), player_ids=players["player_id"].to_numpy())
        return cls(min_minutes, references)

    def statistics_for(self, position: str) -> list[str]:
        return self.references[position].statistics

    def player_percentiles(self, position: str, values: dict[str, float]) -> dict[str, float]:
        """Percentiles of a player, measured against the reference players of the position."""
        reference = self.references[position]
        return {name: float(percentile_rank(reference.sorted_values[name], values[name]))
                for name in reference.statistics}

    @staticmethod
    def score_roles(position: str, percentiles: dict[str, float]) -> dict[str, float]:
        """Score (0 to 100) of every role of the position."""
        return {role: sum(weight * percentiles[name] for name, weight in weights.items())
                for role, weights in ROLE_DEFINITIONS[position].items()}

    def find_similar(self, position: str, role: str, percentiles: dict[str, float], exclude_player_id: str,
                     limit: int, min_score: float) -> list[tuple[str, float, float]]:
        """Return (player_squad_id, distance, role_score) of the closest players, closest first.

        Only players with a role score of at least min_score are candidates. The distance is
        measured between the percentiles of the statistics of the role.
        """
        reference = self.references[position]
        weights = ROLE_DEFINITIONS[position][role]
        columns = [reference.statistics.index(name) for name in weights]
        candidates = reference.percentiles[:, columns]
        scores = candidates @ np.array(list(weights.values()))
        distances = np.linalg.norm(candidates - np.array([percentiles[name] for name in weights]), axis=1)

        allowed = (scores >= min_score) & (reference.player_ids != exclude_player_id)
        order = np.argsort(np.where(allowed, distances, np.inf))[:limit]
        return [(str(reference.player_squad_ids[i]), float(distances[i]), float(scores[i]))
                for i in order if allowed[i]]

    def top_players(self, role: str, positions: list[str], limit: int) -> list[tuple[str, float]]:
        """Return (player_squad_id, role_score) of the players with the best score in a role, best first."""
        found = []
        for position in positions:
            weights = ROLE_DEFINITIONS[position].get(role)
            if weights is None:
                continue
            reference = self.references[position]
            columns = [reference.statistics.index(name) for name in weights]
            scores = reference.percentiles[:, columns] @ np.array(list(weights.values()))
            found += zip(reference.player_squad_ids, scores)
        found.sort(key=lambda item: item[1], reverse=True)
        return [(str(player_squad_id), float(score)) for player_squad_id, score in found[:limit]]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path: Path) -> "PlayerRoleModel | None":
        """Load a trained model, or return None if it was not trained yet."""
        if not path.exists():
            return None
        return joblib.load(path)
