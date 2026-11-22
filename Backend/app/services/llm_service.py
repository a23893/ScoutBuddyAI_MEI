from app.core.config import SUPPORTED_LLMS, settings
from app.core.errors import InvalidRequestError, LLMUnavailableError
from app.llm.ollama_client import OllamaClient, resolve_model
from app.schemas.ai_query_schema import LLMHealthResponse, LLMModelStatus


class LLMService:
    def __init__(self, client: OllamaClient):
        self.client = client

    def get_health(self) -> LLMHealthResponse:
        """Can the API reach Ollama, and which of the supported models are installed and loaded?"""
        try:
            default_model = resolve_model(None)
        except InvalidRequestError:
            default_model = f"{settings.ollama_model} (not a supported model)"
        try:
            status = self.client.get_status()
        except LLMUnavailableError as error:
            models = [LLMModelStatus(alias=alias, name=name, installed=False, loaded=False)
                      for alias, name in SUPPORTED_LLMS.items()]
            return LLMHealthResponse(ollama_reachable=False, ollama_url=self.client.base_url,
                                     default_model=default_model, models=models, error=str(error))
        models = [LLMModelStatus(alias=alias, name=name, installed=name in status["installed"],
                                 loaded=name in status["loaded"]) for alias, name in SUPPORTED_LLMS.items()]
        return LLMHealthResponse(ollama_reachable=True, ollama_url=self.client.base_url,
                                 ollama_version=status["version"], default_model=default_model, models=models)
