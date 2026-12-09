import numpy as np
import pandas as pd
import pytest

from app.ml.evaluate_models import reidentification_ranks, same_name, summarize_ranks
from app.ml.statistical_similarity import StatisticalSimilarityModel
from tests.test_statistical_similarity import make_data

# python -m app.ml.evaluate_models

def test_question_marks_match_any_letter():
    assert same_name("Luka Modri?", "Luka Modrić")
    assert same_name("Luka Modrić", "Luka Modrić")
    assert not same_name("Luka Modrix", "Luka Modrić")
    assert not same_name("Luka Modri?", "Luka Modrić Jr")


def test_rank_of_the_same_player_and_metrics():
    model = StatisticalSimilarityModel.train(make_data(), min_minutes=600)
    queries = pd.DataFrame([
        ("p3", "FW", 3.0, 3.0),  # closest to itself
        ("p1", "FW", 1.0, 1.05),  # p1 has two squads, the first one found counts
        ("p4", "FW", 1.0, 1.0),  # changed a lot: last of the 5 forwards
        ("p2", "DF", 1.1, 1.0),  # not a defender in the model: skipped
    ], columns=["player_id", "pos_primary", "shots", "tackles"])

    ranks = reidentification_ranks(model, queries, np.random.default_rng(0))
    assert ranks["rank"].tolist() == [1, 1, 5]

    summary = summarize_ranks(ranks).loc["ALL"]
    assert summary["Recall@1"] == pytest.approx(2 / 3)
    assert summary["Recall@5"] == 1
    assert summary["MRR"] == pytest.approx((1 + 1 + 1 / 5) / 3)
