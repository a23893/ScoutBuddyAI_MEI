from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


# The local LLMs that can be used by the query parser: alias -> Ollama model name.
SUPPORTED_LLMS = {
    "qwen3": "qwen3:4b",
    "gemma3": "gemma3:4b",
    "llama3.2": "llama3.2:3b",
}


class Settings(BaseSettings):
    """Application settings, read from environment variables or Backend/.env."""

    database_url: str = "mysql+pymysql://root@localhost:3306/ai_scout_buddy"

    # Similarity model: trained from bd_ml, only players with enough minutes are used.
    training_data_path: Path = PROJECT_DIR / "bd_ml" / "player_stats_ml.csv"
    similarity_model_path: Path = BACKEND_DIR / "artifacts" / "statistical_similarity.joblib"
    min_training_minutes: int = 600
    default_similar_limit: int = 10

    # Player roles: scores go from 0 to 100.
    role_model_path: Path = BACKEND_DIR / "artifacts" / "player_roles.joblib"
    role_secondary_min_score: float = 60  # a role below this score is not shown as a secondary role
    role_similarity_min_score: float = 60  # only players with at least this role score are similar candidates

    # Column dictionary (name : description) written by scripts/build_database.py, used to explain statistics to the LLM.
    columns_doc_path: Path = PROJECT_DIR / "Data" / "colunas.md"

    # Local LLM (Ollama). OLLAMA_MODEL can be an alias (qwen3) or a full name (qwen3:4b), see SUPPORTED_LLMS.
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3"
    ollama_timeout_seconds: float = 120  # the first request loads the model into memory, which can be slow
    ollama_keep_alive: str = "10m"  # how long Ollama keeps the model in memory after a request

    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")


settings = Settings()
