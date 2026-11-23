"""API tests against the real MySQL database and the trained model.

They are skipped when the database or the model is not available.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import settings
from app.database.connection import engine
from app.main import app


def database_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1 FROM player_stats LIMIT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not database_available() or not settings.similarity_model_path.exists(),
    reason="needs the MySQL database and a trained similarity model",
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def find_player_id(client, name: str) -> str:
    return client.get("/api/players", params={"search": name}).json()["items"][0]["player_id"]


def test_search_ignores_accents(client):
    items = client.get("/api/players", params={"search": "brozovic"}).json()["items"]
    assert items[0]["player_name"] == "Marcelo Brozović"


def test_list_filters_and_pagination(client):
    body = client.get("/api/players", params={"position": "GK", "min_minutes": 2000, "page_size": 5}).json()
    assert body["total"] > 5 and len(body["items"]) == 5
    assert all(item["position_primary"] == "GK" and item["minutes"] >= 2000 for item in body["items"])


def test_player_detail_and_statistics(client):
    player_id = find_player_id(client, "Lewandowski")
    detail = client.get(f"/api/players/{player_id}").json()
    assert detail["squads"][0]["squad_name"] == "Bayern Munich"
    statistics = client.get(f"/api/players/{player_id}/statistics").json()["statistics"]
    assert statistics["goals"] == 35 and statistics["goals_per90"] == 1.07


def test_similar_players(client):
    player_id = find_player_id(client, "Lewandowski")
    body = client.get(f"/api/players/{player_id}/similar/statistics", params={"limit": 5}).json()
    similar = body["similar_players"]
    assert len(similar) == 5
    assert all(p["player_id"] != player_id and p["position_primary"] == "FW" for p in similar)
    assert [p["rank"] for p in similar] == [1, 2, 3, 4, 5]
    assert [p["distance"] for p in similar] == sorted(p["distance"] for p in similar)


def test_unknown_player_returns_404(client):
    assert client.get("/api/players/unknown").status_code == 404
    assert client.get("/api/players/unknown/similar/statistics").status_code == 404


def test_player_by_name(client):
    body = client.get("/api/players/by-name/lewandowski").json()
    assert body["player_name"] == "Robert Lewandowski"
    statistics = client.get("/api/players/by-name/lewandowski/statistics").json()["statistics"]
    assert statistics["goals"] == 35


def test_similar_players_by_name(client):
    response = client.get("/api/players/by-name/Marcelo Brozović/similar/statistics", params={"limit": 3})
    assert response.status_code == 200
    assert len(response.json()["similar_players"]) == 3


def test_ambiguous_name_returns_candidates(client):
    response = client.get("/api/players/by-name/Rodrigo")
    assert response.status_code == 409
    assert len(response.json()["candidates"]) == 2


def test_unknown_name_returns_404(client):
    assert client.get("/api/players/by-name/zzzz").status_code == 404


def test_player_roles(client):
    body = client.get("/api/players/by-name/lewandowski/roles").json()
    assert body["status"] == "ok" and body["dominant_role"]["role"] == "Goal Scorer"
    scores = [r["score"] for r in body["roles"]]
    assert scores == sorted(scores, reverse=True) and all(0 <= s <= 100 for s in scores)


def test_player_with_few_minutes_has_insufficient_data(client):
    body = client.get("/api/players/by-name/Javier Llabres/roles").json()
    assert body["status"] == "insufficient_data" and body["dominant_role"] is None


def test_goalkeeper_has_a_single_role(client):
    body = client.get("/api/players/by-name/Manuel Neuer/roles").json()
    assert [r["role"] for r in body["roles"]] == ["Ball Playing Keeper"]


def test_similar_players_by_role(client):
    body = client.get("/api/players/by-name/Kevin De Bruyne/similar/roles", params={"limit": 5}).json()
    assert body["role"] == "Attacking Midfielder" and len(body["similar_players"]) == 5
    assert all(p["position_primary"] == "MF" and p["player_name"] != "Kevin De Bruyne"
               for p in body["similar_players"])


def test_invalid_role_for_the_position_returns_422(client):
    response = client.get("/api/players/by-name/lewandowski/similar/roles", params={"role": "Destroyer"})
    assert response.status_code == 422


def test_percentiles(client):
    response = client.get("/api/players/by-name/lewandowski/percentiles",
                          params={"statistics": ["goals_per90", "tkl_won_per90"]})
    body = response.json()
    assert response.status_code == 200 and body["player"]["position_primary"] == "FW"
    assert body["percentiles"]["goals_per90"]["percentile"] > 95
    assert body["percentiles"]["goals_per90"]["value"] == 1.07
    assert all(0 <= p["percentile"] <= 100 for p in body["percentiles"].values())


def test_percentiles_of_unknown_statistic_returns_422(client):
    response = client.get("/api/players/by-name/lewandowski/percentiles", params={"statistics": ["magic"]})
    assert response.status_code == 422


def test_percentiles_can_use_another_position(client):
    """Lewandowski is a forward: as a midfielder his goals are far above the other midfielders."""
    params = {"statistics": ["goals_per90"]}
    as_forward = client.get("/api/players/by-name/lewandowski/percentiles", params=params).json()
    as_midfielder = client.get("/api/players/by-name/lewandowski/percentiles", params={**params, "position": "MF"}).json()
    assert as_midfielder["reference_group"].startswith("MF")
    assert as_midfielder["percentiles"]["goals_per90"]["percentile"] > as_forward["percentiles"]["goals_per90"]["percentile"] - 5
    assert client.get("/api/players/by-name/lewandowski/percentiles",
                      params={**params, "position": "XX"}).status_code == 422


def test_list_can_be_sorted_in_both_directions(client):
    ascending = client.get("/api/players", params={"sort_by": "age", "sort_dir": "asc", "page_size": 5}).json()["items"]
    descending = client.get("/api/players", params={"sort_by": "age", "sort_dir": "desc", "page_size": 5}).json()["items"]
    assert [p["age"] for p in ascending] == sorted(p["age"] for p in ascending)
    assert [p["age"] for p in descending] == sorted((p["age"] for p in descending), reverse=True)
    assert ascending[0]["age"] < descending[0]["age"]


def test_list_can_include_statistics_and_sort_by_them(client):
    body = client.get("/api/players", params={"sort_by": "goals", "sort_dir": "desc", "page_size": 3,
                                              "statistics": ["goals", "assists"]}).json()
    goals = [p["statistics"]["goals"] for p in body["items"]]
    assert goals == sorted(goals, reverse=True) and goals[0] >= 20
    assert set(body["items"][0]["statistics"]) == {"goals", "assists"}
    assert client.get("/api/players").json()["items"][0]["statistics"] == {}


def test_list_refuses_unknown_sort_column_and_statistic(client):
    assert client.get("/api/players", params={"sort_by": "magic"}).status_code == 422
    assert client.get("/api/players", params={"statistics": ["magic"]}).status_code == 422


def test_position_filter_includes_the_second_position(client):
    forwards = client.get("/api/players", params={"position": "FW", "page_size": 100, "min_minutes": 2000}).json()
    second_position = [p for p in forwards["items"] if p["position_primary"] != "FW"]
    assert second_position and all(p["position"].endswith("FW") for p in second_position)
    assert any(p["position_primary"] == "FW" for p in forwards["items"])
