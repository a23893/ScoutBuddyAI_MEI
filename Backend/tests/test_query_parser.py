import json

import pytest

from app.core.errors import InvalidRequestError, LLMInvalidOutputError
from app.llm.ollama_client import resolve_model
from app.llm.query_parser import QueryParser, ReferenceData, build_json_schema, build_system_prompt
from app.ml.role_definitions import ROLE_DEFINITIONS
from tests.stub_llm import StubLLMClient

REFERENCE = ReferenceData(competitions=["La Liga", "Premier League"], squads=["Arsenal", "Barcelona"],
                          nations={"ESP", "ENG"},
                          statistics={"goals": "Goals (season total)", "goals_per90": "Goals (per 90 minutes)",
                                      "tkl_won_per90": "Tackles won (per 90 minutes)"})


def parse(answer, query_type=None, message="any message"):
    client = StubLLMClient(answer)
    return QueryParser(client).parse(message, query_type, "qwen3:4b", REFERENCE), client


def test_values_are_replaced_by_real_ones_from_the_database():
    parsed, _ = parse({"query_type": "FILTER", "competition": "la liga", "squad": "arsenal fc",
                       "nation": "esp", "role": "destroyer", "position": "MF"})
    assert (parsed.competition, parsed.squad, parsed.nation, parsed.role) == ("La Liga", "Arsenal", "ESP", "Destroyer")


def test_blank_values_written_by_the_llm_become_none():
    parsed, _ = parse({"query_type": "STATISTICAL_SIMILARITY", "reference_player": "Pedri", "role": "",
                       "squad": "null", "competition": "None"})
    assert parsed.role is None and parsed.squad is None and parsed.competition is None


def test_query_type_chosen_by_the_user_wins():
    parsed, client = parse({"query_type": "FILTER", "reference_player": "Pedri"}, query_type="ROLE_SIMILARITY")
    assert parsed.query_type == "ROLE_SIMILARITY"
    assert "ROLE_SIMILARITY" in client.last_user_message  # the LLM was told too


@pytest.mark.parametrize("answer", [
    {"query_type": "FILTER", "competition": "Eredivisie"},
    {"query_type": "FILTER", "squad": "Real Nowhere"},
    {"query_type": "FILTER", "nation": "XXX"},
    {"query_type": "FILTER", "role": "Wizard"},
    {"query_type": "DELETE_EVERYTHING"},
    "this is not json",
])
def test_invalid_llm_output_is_refused(answer):
    with pytest.raises(LLMInvalidOutputError):
        parse(answer)


@pytest.mark.parametrize("answer", [
    {"query_type": "FILTER"},                                        # no condition at all
    {"query_type": "STATISTICAL_SIMILARITY"},                        # no reference player
    {"query_type": "HYBRID_SEARCH", "position": "MF"},               # no reference player
    {"query_type": "FILTER", "position": "FW", "role": "Destroyer"},  # Destroyer is not a forward role
    {"query_type": "FILTER", "min_age": 30, "max_age": 20},
])
def test_queries_that_cannot_be_answered_ask_the_user_for_more(answer):
    with pytest.raises(InvalidRequestError):
        parse(answer)


def test_statistic_conditions_and_sort_by_are_kept():
    parsed, _ = parse({"query_type": "FILTER", "position": "FW", "sort_by": "tkl_won_per90",
                       "statistics": [{"statistic": "goals", "operator": ">=", "value": 15}]})
    assert parsed.sort_by == "tkl_won_per90"
    assert [(c.statistic, c.operator, c.value) for c in parsed.statistics] == [("goals", ">=", 15)]


def test_filler_and_repeated_statistic_conditions_are_dropped():
    parsed, _ = parse({"query_type": "FILTER", "position": "FW", "statistics": [
        {"statistic": "goals", "operator": ">=", "value": 15}, {"statistic": "goals", "operator": ">=", "value": 15},
        {"statistic": "goals_per90", "operator": ">=", "value": 0}]})
    assert len(parsed.statistics) == 1


@pytest.mark.parametrize("answer", [
    {"query_type": "FILTER", "statistics": [{"statistic": "magic", "operator": ">=", "value": 1}]},
    {"query_type": "FILTER", "sort_by": "magic"},
])
def test_unknown_statistics_are_refused(answer):
    with pytest.raises(LLMInvalidOutputError):
        parse(answer)


def test_json_schema_has_no_references_and_lists_the_statistics():
    schema = build_json_schema(REFERENCE)
    assert "$ref" not in json.dumps(schema)  # Ollama stops answering when the schema has $ref
    assert schema["properties"]["sort_by"]["anyOf"][0]["enum"] == sorted(REFERENCE.statistics)


def test_prompt_lists_every_role_league_and_squad():
    prompt = build_system_prompt(REFERENCE)
    for roles in ROLE_DEFINITIONS.values():
        for role in roles:
            assert role in prompt
    assert "La Liga" in prompt and "Barcelona" in prompt
    assert "tkl_won_per90: Tackles won (per 90 minutes)" in prompt


def test_model_aliases():
    assert resolve_model("gemma3") == "gemma3:4b"
    assert resolve_model("llama3.2:3b") == "llama3.2:3b"
    assert resolve_model(None).endswith(("4b", "3b"))
    with pytest.raises(InvalidRequestError):
        resolve_model("gpt4")
