import pandas as pd

from app.ml.statistical_similarity import CONTEXT_COLUMNS, StatisticalSimilarityModel


def make_data() -> pd.DataFrame:
    """Six forwards and three defenders with two statistics each."""
    rows = [
        ("a", "p1", "FW", 900, 1.0, 1.0),
        ("b", "p2", "FW", 900, 1.1, 1.0),   # closest to p1
        ("c", "p3", "FW", 900, 3.0, 3.0),
        ("d", "p4", "FW", 900, 5.0, 5.0),
        ("e", "p1", "FW", 900, 1.0, 1.1),   # second squad of p1
        ("f", "p6", "FW", 300, 1.05, 1.0),  # too few minutes
        ("g", "p7", "DF", 900, 1.0, 1.0),
        ("h", "p8", "DF", 900, 2.0, 2.0),
        ("i", "p9", "DF", 900, 4.0, 4.0),
    ]
    data = pd.DataFrame(rows, columns=["player_squad_id", "player_id", "pos_primary", "minutes", "shots", "tackles"])
    for column in CONTEXT_COLUMNS:
        if column not in data:
            data[column] = "x"
    return data


def test_closest_player_comes_first_and_reference_is_excluded():
    model = StatisticalSimilarityModel.train(make_data(), min_minutes=600)
    results = model.find_similar("FW", [1.0, 1.0], exclude_player_id="p1", limit=3)
    ids = [player_squad_id for player_squad_id, _ in results]
    assert ids[0] == "b"
    assert "a" not in ids and "e" not in ids
    distances = [distance for _, distance in results]
    assert distances == sorted(distances)


def test_players_with_few_minutes_are_not_in_the_model():
    model = StatisticalSimilarityModel.train(make_data(), min_minutes=600)
    results = model.find_similar("FW", [1.05, 1.0], exclude_player_id="none", limit=10)
    assert "f" not in [player_squad_id for player_squad_id, _ in results]


def test_only_players_of_the_same_position_are_returned():
    model = StatisticalSimilarityModel.train(make_data(), min_minutes=600)
    results = model.find_similar("DF", [1.0, 1.0], exclude_player_id="p7", limit=10)
    assert {player_squad_id for player_squad_id, _ in results} == {"h", "i"}


def test_model_can_be_saved_and_loaded(tmp_path):
    model = StatisticalSimilarityModel.train(make_data(), min_minutes=600)
    model.save(tmp_path / "model.joblib")
    loaded = StatisticalSimilarityModel.load(tmp_path / "model.joblib")
    assert loaded.feature_names == ["shots", "tackles"]
    assert StatisticalSimilarityModel.load(tmp_path / "missing.joblib") is None
