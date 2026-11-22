import httpx

from app.core.config import SUPPORTED_LLMS, settings
from app.core.errors import InvalidRequestError, LLMUnavailableError


def resolve_model(name: str | None) -> str:
    """Accept an alias (qwen3) or a full Ollama name (qwen3:4b) of a supported model."""
    name = (name or settings.ollama_model).strip()
    if name in SUPPORTED_LLMS:
        return SUPPORTED_LLMS[name]
    if name in SUPPORTED_LLMS.values():
        return name
    raise InvalidRequestError(f"Unknown model '{name}'. Supported models: {', '.join(SUPPORTED_LLMS)}")


class OllamaClient:
    """Small client for the Ollama HTTP API (https://github.com/ollama/ollama/blob/main/docs/api.md)."""

    def __init__(self, base_url: str = settings.ollama_url, timeout: float = settings.ollama_timeout_seconds):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def chat_json(self, model: str, system_prompt: str, user_message: str, json_schema: dict) -> str:
        """Ask the model for an answer that follows the JSON schema and return it as text."""
        return self._chat(model, system_prompt, user_message, json_schema)

    def _chat(self, model: str, system_prompt: str, user_message: str, json_schema: dict) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
            "stream": False,
            "keep_alive": settings.ollama_keep_alive,
            "format": json_schema,  # structured output: Ollama only lets the model write valid JSON
            "options": {"temperature": 0, "num_ctx": 8192},
        }
        if model.startswith("qwen3"):
            payload["think"] = False  # Qwen3 would otherwise "think" for a long time before answering
        try:
            response = httpx.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
        except httpx.ConnectError:
            raise LLMUnavailableError(f"Cannot reach Ollama at {self.base_url}. Start it with: ollama serve")
        except httpx.TimeoutException:
            raise LLMUnavailableError(f"Ollama did not answer within {self.timeout:g} seconds")
        if response.status_code == 404:
            raise LLMUnavailableError(f"Model {model} is not installed. Run: ollama pull {model}")
        if response.status_code != 200:
            raise LLMUnavailableError(f"Ollama returned an error ({response.status_code}): {response.text[:200]}")
        return response.json()["message"]["content"]

    def get_status(self) -> dict:
        """Version, installed models and loaded models. Raises LLMUnavailableError if Ollama is not reachable."""
        try:
            version = httpx.get(f"{self.base_url}/api/version", timeout=3).json()["version"]
            installed = [m["name"] for m in httpx.get(f"{self.base_url}/api/tags", timeout=3).json()["models"]]
            loaded = [m["name"] for m in httpx.get(f"{self.base_url}/api/ps", timeout=3).json()["models"]]
        except (httpx.HTTPError, KeyError, ValueError):
            raise LLMUnavailableError(f"Cannot reach Ollama at {self.base_url}. Start it with: ollama serve")
        return {"version": version, "installed": installed, "loaded": loaded}
