"""Evaluate the precision of the statistical similarity model and the player role model.

1. Statistical similarity - re-identification across seasons (Recall@k and MRR).
   The model is trained with 2021-2022 (bd_ml). Every player of the 2022-2023 file is used as a
   reference and searched among the 2021-2022 players: the same player in 2021-2022 should be one
   of the closest. Recall@k is the share of players found in the top k, MRR the average of
   1 / position where the player was found. Both are compared with a random order of the players.

2. Player roles - behavioral tests on the real players (bd_ml).
   Rules every role must follow, for example "more goals never lowers the Goal Scorer score",
   and expectations from the positions, for example "wing-backs (DFMF, DFFW) are more
   Offensive Defenders than pure defenders".

Run from the Backend folder:
    python -m app.ml.evaluate_models
"""

import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.core.config import PROJECT_DIR, settings
from app.ml.player_roles import PlayerRoleModel
from app.ml.role_definitions import ROLE_DEFINITIONS
from app.ml.statistical_similarity import CONTEXT_COLUMNS, StatisticalSimilarityModel

sys.path.insert(0, str(PROJECT_DIR / "scripts"))
from build_database import STAT_RAW_COLUMNS, ml_feature_columns  # noqa: E402

NEXT_SEASON_PATH = PROJECT_DIR / "Data" / "2022-2023 Football Player Stats.csv"
PLAYERS_PATH = PROJECT_DIR / "bd_full" / "player.csv"

# 2022-2023 calls dribbles "take-ons".
RENAMED_COLUMNS = {"ToAtt": "DriAtt", "ToSuc": "DriSucc", "ToSuc%": "DriSucc%"}
# The source changed how these are counted in 2022-2023 (season averages differ 2 to 4 times), so they are left out.
CHANGED_DEFINITIONS = {"Sw", "CkStr", "CarProg"}

K_VALUES = (1, 5, 10)
RANDOM_REPEATS = 100

# Role expectations from the positions: (position, role, secondary positions expected to score higher, lower).
# An empty secondary position means the player plays only the primary position.
POSITION_EXPECTATIONS = [
    ("DF", "Offensive Defender", {"MF", "FW"}, {""}),
    ("DF", "Aerial Stopper", {""}, {"MF", "FW"}),
    ("MF", "Attacking Midfielder", {"FW"}, {"DF"}),
    ("MF", "Destroyer", {"DF"}, {"FW"}),
    ("FW", "Playmaker", {"MF"}, {""}),
    ("FW", "Goal Scorer", {""}, {"MF"}),
]


# ---------------------------------------------------------------- 1. Statistical similarity


def same_name(lossy: str, name: str) -> bool:
    """The source replaced letters it could not encode with "?", so "?" matches any letter."""
    return len(lossy) == len(name) and all(a == "?" or a == b for a, b in zip(lossy, name))


def load_next_season(min_minutes: int) -> pd.DataFrame:
    """2022-2023 players with enough minutes, with the bd_ml column names. Only shared statistics are kept."""
    raw = pd.read_csv(NEXT_SEASON_PATH, sep=";", encoding="cp1252").rename(columns=RENAMED_COLUMNS)
    raw = raw[raw["Min"] >= min_minutes].copy()
    raw["Goals"] = raw["Goals"] / raw["90s"]  # the only statistic given as a season total in 2022-2023
    features = {raw_name: feature for raw_name, feature in zip(STAT_RAW_COLUMNS, ml_feature_columns())
                if raw_name in raw.columns and raw_name not in CHANGED_DEFINITIONS}
    data = raw[list(features)].rename(columns=features)
    data["player_name"] = raw["Player"]
    data["birth_year"] = pd.to_numeric(raw["Born"], errors="coerce").fillna(0).astype(int)
    data["pos_primary"] = raw["Pos"].str[:2]
    return data


def match_players(next_season: pd.DataFrame, players: pd.DataFrame) -> pd.Series:
    """player_id of 2021-2022 for every 2022-2023 row (same name and birth year), None when not found."""
    by_birth_year = {}
    for player in players.itertuples():
        by_birth_year.setdefault(player.birth_year, []).append(player)
    matches = []
    for row in next_season.itertuples():
        found = {p.player_id for p in by_birth_year.get(row.birth_year, []) if same_name(row.player_name, p.player_name)}
        matches.append(found.pop() if len(found) == 1 else None)
    return pd.Series(matches, index=next_season.index)


def reidentification_ranks(model: StatisticalSimilarityModel, queries: pd.DataFrame,
                           rng: np.random.Generator) -> pd.DataFrame:
    """Position in the results of the same player, for the model and for a random order.

    queries needs player_id, pos_primary and the model features. A query is skipped when the
    player is not among the 2021-2022 players of that position (too few minutes or another position).
    """
    rows = []
    for query in queries.itertuples(index=False):
        index = model.indexes.get(query.pos_primary)
        if index is None:
            continue
        targets = set(index.player_squad_ids[index.player_ids == query.player_id])
        if not targets:
            continue
        features = [getattr(query, name) for name in model.feature_names]
        results = model.find_similar(query.pos_primary, features, exclude_player_id="", limit=len(index.player_ids))
        rank = next(i for i, (player_squad_id, _) in enumerate(results, start=1) if player_squad_id in targets)
        random_ranks = np.array([1 + rng.choice(len(results), size=len(targets), replace=False).min()
                                 for _ in range(RANDOM_REPEATS)])
        rows.append({
            "position": query.pos_primary, "rank": rank, "random_mrr": float(np.mean(1 / random_ranks)),
            **{f"random_recall@{k}": float(np.mean(random_ranks <= k)) for k in K_VALUES},
        })
    return pd.DataFrame(rows)


def summarize_ranks(ranks: pd.DataFrame) -> pd.DataFrame:
    """Recall@k and MRR of the model and of the random order, per position and for all players."""
    groups = [(position, group) for position, group in ranks.groupby("position")] + [("ALL", ranks)]
    rows = []
    for position, group in groups:
        row = {"position": position, "players": len(group)}
        for k in K_VALUES:
            row[f"Recall@{k}"] = float(np.mean(group["rank"] <= k))
        row["MRR"] = float(np.mean(1 / group["rank"]))
        row["random Recall@10"] = group["random_recall@10"].mean()
        row["random MRR"] = group["random_mrr"].mean()
        rows.append(row)
    return pd.DataFrame(rows).set_index("position")


def evaluate_statistical_similarity(data: pd.DataFrame, min_minutes: int) -> None:
    next_season = load_next_season(min_minutes)
    features = [column for column in next_season.columns if column in data.columns and column not in CONTEXT_COLUMNS]
    model = StatisticalSimilarityModel.train(data[CONTEXT_COLUMNS + features], min_minutes)

    next_season["player_id"] = match_players(next_season, pd.read_csv(PLAYERS_PATH))
    queries = next_season.dropna(subset=["player_id"])
    ranks = reidentification_ranks(model, queries, np.random.default_rng(0))

    print("1. STATISTICAL SIMILARITY - re-identification 2022-2023 -> 2021-2022")
    print(f"   {len(model.feature_names)} statistics shared by both seasons (the model uses {data.shape[1] - len(CONTEXT_COLUMNS)})")
    print(f"   {len(next_season)} players in 2022-2023 with {min_minutes}+ minutes, {len(queries)} found in 2021-2022, "
          f"{len(ranks)} with {min_minutes}+ minutes and the same position in both seasons\n")
    print(summarize_ranks(ranks).to_string(float_format=lambda value: f"{value:.3f}"))
    print()


# ---------------------------------------------------------------- 2. Player roles


@dataclass
class BehaviorResult:
    name: str
    passed: int
    total: int
    detail: str = ""


def reference_values(model: PlayerRoleModel, data: pd.DataFrame, position: str) -> list[dict[str, float]]:
    """Statistics of the reference players of a position, in the order of the model."""
    reference = model.references[position]
    rows = data.set_index("player_squad_id").loc[reference.player_squad_ids, reference.statistics]
    return rows.to_dict("records")


def check_more_is_better(model: PlayerRoleModel, data: pd.DataFrame) -> BehaviorResult:
    """Making a player the best in one statistic of a role raises the role score (unless already the best)."""
    passed = total = 0
    for position, roles in ROLE_DEFINITIONS.items():
        top = {name: values[-1] + 1 for name, values in model.references[position].sorted_values.items()}
        for values in reference_values(model, data, position):
            before_percentiles = model.player_percentiles(position, values)
            before = model.score_roles(position, before_percentiles)
            for role, weights in roles.items():
                for name in weights:
                    after = model.score_roles(position, model.player_percentiles(position, {**values, name: top[name]}))
                    total += 1
                    passed += after[role] > before[role] or before_percentiles[name] == 100
    return BehaviorResult("More is better: being the best in a role statistic raises the role score", passed, total)


def check_other_statistics_ignored(model: PlayerRoleModel, data: pd.DataFrame) -> BehaviorResult:
    """Changing a statistic that is not part of a role does not change the role score."""
    passed = total = 0
    for position, roles in ROLE_DEFINITIONS.items():
        statistics = model.statistics_for(position)
        top = {name: values[-1] + 1 for name, values in model.references[position].sorted_values.items()}
        for values in reference_values(model, data, position):
            before = model.score_roles(position, model.player_percentiles(position, values))
            for role, weights in roles.items():
                for name in (s for s in statistics if s not in weights):
                    after = model.score_roles(position, model.player_percentiles(position, {**values, name: top[name]}))
                    total += 1
                    passed += abs(after[role] - before[role]) < 1e-9
    return BehaviorResult("Only role statistics count: other statistics do not change the role score", passed, total)


def check_ideal_profiles(model: PlayerRoleModel) -> BehaviorResult:
    """A player who is the best in the statistics of a role, and average in the rest, has that role as dominant."""
    passed = total = 0
    failed = []
    for position, roles in ROLE_DEFINITIONS.items():
        statistics = model.statistics_for(position)
        for role, weights in roles.items():
            scores = model.score_roles(position, {name: 100.0 if name in weights else 50.0 for name in statistics})
            others = [score for other, score in scores.items() if other != role]
            total += 1
            if not others or scores[role] > max(others):
                passed += 1
            else:
                failed.append(f"{position} {role}")
    detail = f"not distinguishable: {', '.join(failed)}" if failed else ""
    return BehaviorResult("Ideal profile: the best player in the statistics of a role has it as dominant role",
                          passed, total, detail)


def check_position_expectations(model: PlayerRoleModel, data: pd.DataFrame) -> BehaviorResult:
    """Average role scores of real players follow what their positions suggest (see POSITION_EXPECTATIONS)."""
    secondary = data.set_index("player_squad_id")["pos_secondary"].fillna("")
    passed = 0
    lines = []
    for position, role, higher, lower in POSITION_EXPECTATIONS:
        reference = model.references[position]
        weights = ROLE_DEFINITIONS[position][role]
        columns = [reference.statistics.index(name) for name in weights]
        scores = pd.Series(reference.percentiles[:, columns] @ np.array(list(weights.values())),
                           index=secondary.loc[reference.player_squad_ids].to_numpy())
        mean_higher = scores[scores.index.isin(higher)].mean()
        mean_lower = scores[scores.index.isin(lower)].mean()
        ok = mean_higher > mean_lower
        passed += ok

        def label(group):
            return position + ("" if group == {""} else "+" + "/".join(sorted(group)))

        lines.append(f"     {'PASS' if ok else 'FAIL'}  {role}: {label(higher)} {mean_higher:.1f} > "
                     f"{label(lower)} {mean_lower:.1f}")
    return BehaviorResult("Positions: average role scores follow the positions of the players",
                          passed, len(POSITION_EXPECTATIONS), "\n".join(lines))


def evaluate_player_roles(data: pd.DataFrame, min_minutes: int) -> None:
    model = PlayerRoleModel.train(data, min_minutes)
    results = [
        check_more_is_better(model, data),
        check_other_statistics_ignored(model, data),
        check_ideal_profiles(model),
        check_position_expectations(model, data),
    ]
    print("2. PLAYER ROLES - behavioral tests on the 2021-2022 players\n")
    for result in results:
        status = "PASS" if result.passed == result.total else "FAIL"
        print(f"   {status}  {result.name}: {result.passed}/{result.total} ({result.passed / result.total:.1%})")
        if result.detail:
            print(result.detail if result.detail.startswith(" ") else f"     {result.detail}")
    passed, total = sum(r.passed for r in results), sum(r.total for r in results)
    print(f"\n   Total: {passed}/{total} checks passed ({passed / total:.1%})")


def main() -> None:
    data = pd.read_csv(settings.training_data_path)
    evaluate_statistical_similarity(data, settings.min_training_minutes)
    evaluate_player_roles(data, settings.min_training_minutes)


if __name__ == "__main__":
    main()
