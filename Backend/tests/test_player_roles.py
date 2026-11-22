import numpy as np
import pandas as pd
import pytest

from app.core.config import PROJECT_DIR
from app.ml.player_roles import PlayerRoleModel, percentile_rank
from app.ml.role_definitions import ROLE_DEFINITIONS

ALL_STATISTICS = sorted({s for roles in ROLE_DEFINITIONS.values() for w in roles.values() for s in w})


def make_data() -> pd.DataFrame:
    """40 random players per position, plus one weak and one strong Goal Scorer and one with few minutes."""
    rng = np.random.default_rng(1)
    rows = []
    for position in ROLE_DEFINITIONS:
        for i in range(40):
            rows.append({"player_squad_id": f"{position}{i}", "player_id": f"p{position}{i}",
                         "pos_primary": position, "minutes": 1000,
                         **{s: float(rng.uniform(0, 10)) for s in ALL_STATISTICS}})
    data = pd.DataFrame(rows)
    data.loc[data.player_squad_id == "FW0", ["goals_per90", "sot_per90", "tou_att_pen_per90"]] = 100.0
    data.loc[data.player_squad_id == "FW1", ["goals_per90", "sot_per90", "tou_att_pen_per90"]] = -1.0
    data.loc[data.player_squad_id == "FW2", "minutes"] = 100
    return data


def test_weights_of_every_role_add_up_to_one():
    for position, roles in ROLE_DEFINITIONS.items():
        for role, weights in roles.items():
            assert sum(weights.values()) == pytest.approx(1), f"{position} {role}"


def test_percentile_rank():
    values = np.array([1.0, 2.0, 3.0, 4.0])
    assert percentile_rank(values, 4.0) == pytest.approx(87.5)
    assert percentile_rank(values, 0.0) == 0
    zeros = np.array([0.0, 0.0, 0.0, 5.0])
    assert percentile_rank(zeros, 0.0) == pytest.approx(37.5)  # ties share the middle rank


def test_best_player_gets_the_highest_role_score():
    model = PlayerRoleModel.train(make_data(), min_minutes=600)
    best = model.score_roles("FW", model.player_percentiles("FW", {s: 100.0 for s in ALL_STATISTICS}))
    worst = model.score_roles("FW", model.player_percentiles("FW", {s: -1.0 for s in ALL_STATISTICS}))
    assert all(score > 95 for score in best.values())
    assert all(score < 5 for score in worst.values())  # ties with the weak player share a low percentile


def test_players_with_few_minutes_are_not_in_the_reference():
    model = PlayerRoleModel.train(make_data(), min_minutes=600)
    assert "FW2" not in model.references["FW"].player_squad_ids
    assert len(model.references["FW"].player_ids) == 39


def test_similar_players_by_role():
    model = PlayerRoleModel.train(make_data(), min_minutes=600)
    reference = model.player_percentiles("FW", {s: 100.0 for s in ALL_STATISTICS})
    results = model.find_similar("FW", "Goal Scorer", reference, exclude_player_id="pFW0", limit=5, min_score=50)
    ids = [player_squad_id for player_squad_id, _, _ in results]
    assert "FW0" not in ids and "FW1" not in ids  # the reference and a player below min_score
    assert [d for _, d, _ in results] == sorted(d for _, d, _ in results)
    assert all(score >= 50 for _, _, score in results)


def test_player_roles_md_matches_the_definitions():
    """player_roles.md is the readable copy of role_definitions.py, they must not drift apart."""
    documented, position = {}, None
    for line in (PROJECT_DIR / "player_roles.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            position = line[3:].strip()
            documented[position] = {}
        elif line.startswith("- "):
            role, statistics = line[2:].split(" - ")
            documented[position][role] = sorted(statistics.split(", "))
    defined = {p: {r: sorted(w) for r, w in roles.items()} for p, roles in ROLE_DEFINITIONS.items()}
    assert documented == defined
