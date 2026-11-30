"""Player summary endpoint with a fake LLM, against the real database."""

import json

import pytest
from fastapi.testclient import TestClient

from app.controllers.ai_controller import get_ollama_client
from app.main import app
from tests.stub_llm import StubLLMClient
from tests.test_api import database_available, pytestmark  # noqa: F401  (skips when MySQL or the models are missing)

SUMMARY = {"profile": "A midfielder.", "strengths": ["Passing."], "weaknesses": [], "overall_assessment": "Good."}


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def summary_of(client, name, llm_answer=SUMMARY, **params):
    stub = StubLLMClient(llm_answer)
    app.dependency_overrides[get_ollama_client] = lambda: stub
    return client.get(f"/api/players/by-name/{name}/summary", params=params), stub


def test_summary_has_the_llm_text_the_roles_and_a_disclaimer(client):
    response, _ = summary_of(client, "Marcelo Brozovic")
    body = response.json()
    assert response.status_code == 200
    assert body["summary"] == SUMMARY
    assert body["dominant_role"]["role"] and body["note"] is None
    assert "video analysis" in body["disclaimer"]


def test_llm_only_receives_the_data_of_the_player(client):
    _, stub = summary_of(client, "Marcelo Brozovic")
    message = stub.last_user_message
    assert "Marcelo Brozović" in message and "Inter" in message and "percentile" in message
    assert "Dominant role" in message


def test_player_with_few_minutes_gets_a_warning_and_no_dominant_role(client):
    response, stub = summary_of(client, "Javier Llabres")
    body = response.json()
    assert body["dominant_role"] is None and "less reliable" in body["note"]
    assert "Warning" in stub.last_user_message


def test_summary_by_player_id(client):
    app.dependency_overrides[get_ollama_client] = lambda: StubLLMClient(SUMMARY)
    player_id = client.get("/api/players/by-name/Kimmich").json()["player_id"]
    assert client.get(f"/api/players/{player_id}/summary").status_code == 200


def test_invalid_llm_answer_returns_502_and_unknown_player_404(client):
    assert summary_of(client, "Marcelo Brozovic", llm_answer=json.dumps({"profile": 1}))[0].status_code == 502
    assert summary_of(client, "Nobody Atall")[0].status_code == 404


COMPARISON = {"overview": "Two players.", "player_a_advantages": ["Passing."], "player_b_advantages": [],
              "verdict": "Different."}


def comparison_of(client, name_a, name_b, llm_answer=COMPARISON):
    stub = StubLLMClient(llm_answer)
    app.dependency_overrides[get_ollama_client] = lambda: stub
    ids = [client.get(f"/api/players/by-name/{name}").json()["player_id"] for name in (name_a, name_b)]
    response = client.get("/api/comparison/summary", params={"player_a": ids[0], "player_b": ids[1]})
    return response, stub


def test_comparison_has_the_llm_text_and_the_roles_of_both_players(client):
    response, stub = comparison_of(client, "Marcelo Brozovic", "Kimmich")
    body = response.json()
    assert response.status_code == 200
    assert body["comparison"] == COMPARISON
    assert body["player_a"]["player"]["player_name"] == "Marcelo Brozović"
    assert body["player_a"]["dominant_role"] and body["player_b"]["dominant_role"]
    assert "video analysis" in body["disclaimer"]
    message = stub.last_user_message
    assert "Player A: Marcelo Brozović" in message and "Player B: Joshua Kimmich" in message
    assert " | B " in message


def test_comparison_of_players_of_different_positions_and_few_minutes(client):
    response, stub = comparison_of(client, "Kimmich", "Javier Llabres")
    body = response.json()
    assert response.status_code == 200
    assert body["player_b"]["dominant_role"] is None and "less reliable" in body["player_b"]["note"]
    assert "Warning" in stub.last_user_message


def test_comparison_errors(client):
    assert comparison_of(client, "Kimmich", "Kimmich")[0].status_code == 422
    assert comparison_of(client, "Kimmich", "Marcelo Brozovic", llm_answer=json.dumps({"overview": 1}))[0].status_code == 502
    app.dependency_overrides[get_ollama_client] = lambda: StubLLMClient(COMPARISON)
    assert client.get("/api/comparison/summary", params={"player_a": "nobody", "player_b": "x"}).status_code == 404
