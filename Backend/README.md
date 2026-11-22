# ScoutBuddy AI - Backend

FastAPI backend following MVC:

| Folder | Role |
|---|---|
| `app/controllers` | HTTP endpoints (routes), thin, they only call a service |
| `app/services` | Application logic |
| `app/models` | Database tables (SQLAlchemy) |
| `app/schemas` | Request and response shapes (Pydantic), used by Swagger |
| `app/ml` | Statistical similarity model (k-nearest neighbors), player role model and the training script |

## Setup

1. Import `bd_full` into MySQL: `python scripts/import_to_mysql.py` (from the project root).
2. Copy `.env.example` to `.env` and set the MySQL password.
3. Install the dependencies: `pip install -r requirements.txt`
4. Train the models (from this folder, repeat when `bd_ml` or the roles change):
   `python -m app.ml.train_models`
5. Start the API: `python -m uvicorn app.main:app --reload`

Swagger is at http://localhost:8000/docs. Tests: `python -m pytest` (the API tests need MySQL and the trained model).

## Statistical similarity

- Training data is `bd_ml/player_stats_ml.csv`; players with fewer than `MIN_TRAINING_MINUTES` (600) are left out.
- One model per primary position (GK, DF, MF, FW). Statistics are standardized and players are ranked by euclidean distance.
- Any player can be used as reference, even with few minutes. The reference player is never in the results.

## Player roles

- Roles and their statistics are in `app/ml/role_definitions.py` (same content as `player_roles.md` at the project root, a test checks they match).
- Each statistic becomes a percentile among players of the same primary position with 600+ minutes. The score of a role is the weighted average of its percentiles (0 to 100, equal weights for now).
- The dominant role is the highest score. Other roles with a score of at least `ROLE_SECONDARY_MIN_SCORE` (60) are secondary roles. Players below 600 minutes get `insufficient_data`.
- Similar players by role: players with a score of at least `ROLE_SIMILARITY_MIN_SCORE` (60) in that role, ranked by distance between the role percentiles.
