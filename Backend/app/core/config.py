from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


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

    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")


settings = Settings()
