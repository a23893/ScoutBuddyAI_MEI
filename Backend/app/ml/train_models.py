"""Train the statistical similarity model and the player role model from bd_ml.

Run from the Backend folder whenever bd_ml or the role definitions change:
    python -m app.ml.train_models
"""

import pandas as pd

from app.core.config import settings
from app.ml.player_roles import PlayerRoleModel
from app.ml.statistical_similarity import StatisticalSimilarityModel


def main() -> None:
    data = pd.read_csv(settings.training_data_path)
    print(f"Training data: {settings.training_data_path} ({len(data)} rows)")
    print(f"Only players with at least {settings.min_training_minutes} minutes are used.")

    similarity_model = StatisticalSimilarityModel.train(data, settings.min_training_minutes)
    similarity_model.save(settings.similarity_model_path)
    print(f"\nStatistical similarity: {len(similarity_model.feature_names)} features")
    for position, index in sorted(similarity_model.indexes.items()):
        print(f"  {position}: {len(index.player_ids)} players")
    print(f"  saved to {settings.similarity_model_path}")

    role_model = PlayerRoleModel.train(data, settings.min_training_minutes)
    role_model.save(settings.role_model_path)
    print("\nPlayer roles:")
    for position, reference in sorted(role_model.references.items()):
        print(f"  {position}: {len(reference.player_ids)} players, {len(reference.statistics)} statistics")
    print(f"  saved to {settings.role_model_path}")


if __name__ == "__main__":
    main()
