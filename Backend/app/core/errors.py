class NotFoundError(Exception):
    """A requested player, squad or statistics row does not exist (HTTP 404)."""


class ModelNotTrainedError(Exception):
    """The similarity model file is missing, it has to be trained first (HTTP 503)."""


class AmbiguousPlayerError(Exception):
    """A name matches more than one player (HTTP 409). The candidates let the caller choose a player_id."""

    def __init__(self, name: str, candidates: list[dict]):
        super().__init__(f"'{name}' matches {len(candidates)} players, use a player_id or a more specific name")
        self.candidates = candidates


class InvalidRequestError(Exception):
    """The request is valid but cannot be answered, e.g. an unknown role or too few minutes (HTTP 422)."""


class LLMUnavailableError(Exception):
    """Ollama cannot be reached or the model is not installed (HTTP 503)."""


class LLMInvalidOutputError(Exception):
    """The LLM answered with something that is not a valid query, nothing was executed (HTTP 502)."""
