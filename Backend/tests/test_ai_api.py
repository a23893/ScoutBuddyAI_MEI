"""AI endpoints with a fake LLM, so the tests are fast and do not need Ollama. They use the real database."""

import pytest
from fastapi.testclient import TestClient

from app.controllers.ai_controller import get_ollama_client
from app.llm.ollama_client import OllamaClient
from app.main import app
from tests.stub_llm import StubLLMClient
from tests.test_api import database_available, pytestmark  # noqa: F401  (skips when MySQL or the models are missing)


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def ask(client, llm_answer, **body):
    app.dependency_overrides[get_ollama_client] = lambda: StubLLMClient(llm_answer)
    return client.post("/api/ai/query", json={"message": "a request", **body})


def test_filter_query(client):
    response = ask(client, {"query_type": "FILTER", "position": "MF", "competition": "La Liga",
                            "nation": "ESP", "max_age": 21, "limit": 5})
    body = response.json()
    assert response.status_code == 200 and 1 <= len(body["results"]) <= 5
    assert all(p["position_primary"] == "MF" and p["competition_name"] == "La Liga" and p["nation_code"] == "ESP"
               and p["age"] <= 21 for p in body["results"])
    assert "La Liga" in body["interpretation"]


def test_statistical_similarity_query(client):
    body = ask(client, {"query_type": "STATISTICAL_SIMILARITY", "reference_player": "Marcelo Brozovic",
                        "limit": 3}).json()
    assert body["reference"]["player_name"] == "Marcelo Brozović" and len(body["results"]) == 3
    assert all(p["distance"] is not None for p in body["results"])


def test_role_similarity_query_uses_the_dominant_role(client):
    body = ask(client, {"query_type": "ROLE_SIMILARITY", "reference_player": "Kimmich", "limit": 3}).json()
    assert body["parsed_query"]["query_type"] == "ROLE_SIMILARITY"
    assert all(p["role_score"] is not None for p in body["results"])


def test_hybrid_query_applies_the_filters_to_the_similar_players(client):
    body = ask(client, {"query_type": "HYBRID_SEARCH", "reference_player": "Haaland",
                        "competition": "Premier League", "limit": 5}).json()
    assert len(body["results"]) == 5
    assert all(p["competition_name"] == "Premier League" for p in body["results"])
    assert [p["rank"] for p in body["results"]] == [1, 2, 3, 4, 5]


def test_role_filter_query_ranks_by_role_score(client):
    body = ask(client, {"query_type": "FILTER", "role": "Target Man", "position": "FW", "limit": 5}).json()
    scores = [p["role_score"] for p in body["results"]]
    assert len(scores) == 5 and scores == sorted(scores, reverse=True)


def test_parse_does_not_search(client):
    app.dependency_overrides[get_ollama_client] = lambda: StubLLMClient({"query_type": "FILTER", "position": "GK"})
    response = client.post("/api/ai/parse", json={"message": "goalkeepers"})
    body = response.json()
    assert response.status_code == 200
    assert body["position"] == "GK" and body["query_type"] == "FILTER" and "results" not in body  # only the JSON
    assert "X-LLM-Model" in response.headers and "X-LLM-Seconds" in response.headers


def test_ambiguous_player_asks_for_clarification(client):
    response = ask(client, {"query_type": "STATISTICAL_SIMILARITY", "reference_player": "Rodrigo"})
    assert response.status_code == 409 and len(response.json()["candidates"]) == 2


def test_unknown_player_and_invalid_llm_output(client):
    assert ask(client, {"query_type": "STATISTICAL_SIMILARITY", "reference_player": "Nobody Atall"}).status_code == 404
    assert ask(client, "not json").status_code == 502
    assert ask(client, {"query_type": "FILTER"}).status_code == 422


def test_unknown_model_is_refused(client):
    assert ask(client, {"query_type": "FILTER", "position": "GK"}, model="gpt4").status_code == 422


def test_health_when_ollama_is_reachable(client):
    app.dependency_overrides[get_ollama_client] = lambda: StubLLMClient({})
    body = client.get("/api/ai/health").json()
    assert body["ollama_reachable"] is True
    assert {m["alias"]: m["installed"] for m in body["models"]}["qwen3"] is True


def test_health_and_query_when_ollama_is_off(client):
    app.dependency_overrides[get_ollama_client] = lambda: OllamaClient("http://127.0.0.1:9")  # nothing listens here
    health = client.get("/api/ai/health")
    assert health.status_code == 200 and health.json()["ollama_reachable"] is False
    response = client.post("/api/ai/query", json={"message": "goalkeepers"})
    assert response.status_code == 503 and "ollama serve" in response.json()["detail"]


def test_statistic_condition_filters_the_players(client):
    body = ask(client, {"query_type": "FILTER", "position": "FW", "limit": 5,
                        "statistics": [{"statistic": "goals", "operator": ">=", "value": 15}]}).json()
    assert 1 <= len(body["results"]) <= 5
    for player in body["results"]:
        statistics = client.get(f"/api/players/{player['player_id']}/statistics",
                                params={"squad_id": player["squad_id"]}).json()["statistics"]
        assert statistics["goals"] >= 15
    assert "goals >= 15" in body["interpretation"]


def test_sort_by_ranks_the_players_and_ignores_players_with_few_minutes(client):
    body = ask(client, {"query_type": "FILTER", "position": "DF", "sort_by": "tkl_won_per90", "limit": 5}).json()
    values = [client.get(f"/api/players/{p['player_id']}/statistics", params={"squad_id": p["squad_id"]})
              .json()["statistics"]["tkl_won_per90"] for p in body["results"]]
    assert values == sorted(values, reverse=True)
    assert all(p["minutes"] >= 600 for p in body["results"])


def test_statistic_condition_also_filters_similar_players(client):
    body = ask(client, {"query_type": "HYBRID_SEARCH", "reference_player": "Haaland", "limit": 5,
                        "statistics": [{"statistic": "goals", "operator": ">=", "value": 15}]}).json()
    assert len(body["results"]) >= 1


def test_query_returns_a_summary_unless_turned_off(client):
    answer = {"query_type": "FILTER", "position": "GK", "limit": 3}
    assert ask(client, answer).json()["summary"] == "Stub summary."
    assert ask(client, answer, summarize=False).json()["summary"] is None


def test_summary_when_nothing_matches(client):
    body = ask(client, {"query_type": "FILTER", "position": "GK", "max_age": 15, "min_age": 15}).json()
    assert body["results"] == [] and body["summary"] == "No players matched this search."
