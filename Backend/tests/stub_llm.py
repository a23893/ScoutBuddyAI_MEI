import json


class StubLLMClient:
    """Stands in for OllamaClient in tests: always answers with the given query."""

    base_url = "http://stub"

    def __init__(self, answer: dict | str):
        self.answer = answer
        self.last_user_message = None

    def chat_json(self, model, system_prompt, user_message, json_schema) -> str:
        self.last_user_message = user_message
        if "summary" in json_schema["properties"]:  # the call that summarizes the results
            return json.dumps({"summary": "Stub summary."})
        return self.answer if isinstance(self.answer, str) else json.dumps(self.answer)

    def get_status(self) -> dict:
        return {"version": "stub", "installed": ["qwen3:4b"], "loaded": []}
