# ScoutBuddy AI - Backend

FastAPI backend following MVC:

| Folder | Role |
|---|---|
| `app/controllers` | HTTP endpoints (routes), thin, they only call a service |
| `app/services` | Application logic |
| `app/models` | Database tables (SQLAlchemy) |
| `app/schemas` | Request and response shapes (Pydantic), used by Swagger |
| `app/ml` | Statistical similarity model (k-nearest neighbors), player role model, the training and the evaluation scripts |
| `app/llm` | Local LLM (Ollama): client, query parser, summaries, statistics glossary |

## Setup

1. Import `bd_full` into MySQL: `python scripts/import_to_mysql.py` (from the project root).
2. Copy `.env.example` to `.env` and set the MySQL password.
3. Install the dependencies: `pip install -r requirements.txt`
4. Train the models (from this `Backend` folder, repeat when `bd_ml` or the roles change):
   `python -m app.ml.train_models`
5. Start the API **from this `Backend` folder**: `python -m uvicorn app.main:app --reload`

   From the project root use `python -m uvicorn app.main:app --reload --app-dir Backend`
   (without it Python cannot find the `app` module: `ModuleNotFoundError: No module named 'app'`).

Swagger is at http://localhost:8000/docs. Tests: `python -m pytest` (the API tests need MySQL and the trained models).
The AI endpoints need Ollama running, see [LLM_PARSER.md](LLM_PARSER.md).

## Endpoints

Every player endpoint has a `/by-name/{name}` twin: the player is found by name (accents and case ignored)
instead of by `player_id`. An ambiguous name answers `409` with the candidates, an unknown one `404`.
A player who changed squad has one entry per squad: `squad_id` chooses it, the default is the one with most minutes.

### Health

| Endpoint | Description |
|---|---|
| `GET /health` | The API is up, and the similarity and role models are loaded |
| `GET /api/ai/health` | Can the API reach Ollama? Version, and which of the 3 LLMs are installed and loaded in memory |

### Players

| Endpoint | Description |
|---|---|
| `GET /api/players` | List and search players (one item per player and squad). Filters: `search` (name), `position`, `competition`, `squad`, `nation`, `min_age`, `max_age`, `min_minutes`, `page`, `page_size` |
| `GET /api/players/{player_id}` | Player details and the squads the player played for |
| `GET /api/players/{player_id}/statistics` | All statistics of the player (see `Data/colunas.md`) |
| `GET /api/players/by-name/{name}` | Same as the two above, found by name |
| `GET /api/players/by-name/{name}/statistics` | |

### Similar players

| Endpoint | Description |
|---|---|
| `GET /api/players/{player_id}/similar/statistics` | Players with similar statistics (k-NN, same position), closest first, with the `distance`. `limit` |
| `GET /api/players/{player_id}/similar/roles` | Players with a similar profile in a role, with the `role_score`. `role` (default: the dominant role of the player), `limit` |
| `GET /api/players/by-name/{name}/similar/statistics` | Same as the two above, found by name |
| `GET /api/players/by-name/{name}/similar/roles` | |

### Roles

| Endpoint | Description |
|---|---|
| `GET /api/players/{player_id}/roles` | Score (0 to 100) of every role of the player position, dominant and secondary roles. `insufficient_data` below 600 minutes |
| `GET /api/players/by-name/{name}/roles` | Same, found by name |

### AI summary of a player

| Endpoint | Description |
|---|---|
| `GET /api/players/{player_id}/summary` | Short scouting summary (profile, strengths, weaknesses, overall assessment) written by the local LLM from the player statistics and roles only. `model` chooses the LLM. For the player page |
| `GET /api/players/by-name/{name}/summary` | Same, found by name |
| `GET /api/comparison/summary` | Short comparison of two players (overview, where each one is better, verdict) written by the local LLM from the statistics and roles of both players only. Query: `player_a`, `player_b`, optional `squad_a`, `squad_b` and `model`. For the compare page |

### AI search (natural language)

| Endpoint | Description |
|---|---|
| `POST /api/ai/parse` | Message to the structured query as JSON only (validated, nothing is searched) |
| `POST /api/ai/query` | Parse, search the players and return them with a short AI summary of the results |

Body of both: `{"message": "...", "query_type": null, "model": null}`. `query_type` empty means automatic (the LLM
chooses), or force one of `FILTER`, `STATISTICAL_SIMILARITY`, `ROLE_SIMILARITY`, `HYBRID_SEARCH`.
`/query` also accepts `"summarize": false` to skip the summary (faster).

## Statistical similarity

- Training data is `bd_ml/player_stats_ml.csv`; players with fewer than `MIN_TRAINING_MINUTES` (600) are left out.
- One model per primary position (GK, DF, MF, FW). Statistics are standardized and players are ranked by euclidean distance.
- Any player can be used as reference, even with few minutes. The reference player is never in the results.

## Player roles

- Roles and their statistics are in `app/ml/role_definitions.py` (same content as `player_roles.md` at the project root, a test checks they match).
- Each statistic becomes a percentile among players of the same primary position with 600+ minutes. The score of a role is the weighted average of its percentiles (0 to 100, equal weights for now).
- The dominant role is the highest score. Other roles with a score of at least `ROLE_SECONDARY_MIN_SCORE` (60) are secondary roles. Players below 600 minutes get `insufficient_data`.
- Similar players by role: players with a score of at least `ROLE_SIMILARITY_MIN_SCORE` (60) in that role, ranked by distance between the role percentiles.

## Model evaluation

`python -m app.ml.evaluate_models` (from this `Backend` folder) prints the precision of both models:

- **Statistical similarity, re-identification:** trained with 2021-2022, every player of `Data/2022-2023 Football Player Stats.csv`
  is searched among the 2021-2022 players of the same position. Recall@k is the share of players who find themselves in the
  top k, MRR the average of 1 / their position, both compared with a random order. Only the statistics shared by both
  seasons are used (pressures and a few others do not exist in 2022-2023).
- **Player roles, behavioral tests:** a better role statistic raises the role score, other statistics do not change it, the
  ideal profile of every role has it as dominant role, and the average role scores follow the positions
  (e.g. DFMF/DFFW are more Offensive Defenders than pure DF).

## Local LLM

The LLM (Ollama) is used for four things, always with data from the database and never writing SQL or ids:
the query parser (`/api/ai/parse` and `/api/ai/query`), the summary of the players found by a search, the
summary of one player (`/api/players/{player_id}/summary`) and the comparison of two players
(`/api/comparison/summary`). See [LLM_PARSER.md](LLM_PARSER.md) for how it works,
the Ollama commands, how to see the installed and running models, and how to change the model.
