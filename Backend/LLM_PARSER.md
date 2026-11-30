# Local LLM: query parser and summaries

The user types a request ("young Spanish midfielders in La Liga", "players like Pedri but under 21").
A **local LLM** (running in [Ollama](https://ollama.com)) turns it into a structured query, the backend
**validates** it, searches the database, and the LLM writes a short summary of the players found.

```
message --> LLM --> ParsedQuery (JSON) --> validation --> search --> players --> LLM --> summary
            fills a form                   real values     existing services             of the results
```

The LLM never writes SQL, never creates ids and never calls backend functions. It only fills the fields of
`ParsedQuery` (`app/schemas/ai_query_schema.py`). The backend checks every value against the database
(leagues, squads, nations, roles, statistics) and decides which service to call.

## Query types

| Type | Meaning | What runs |
|---|---|---|
| `FILTER` | Describes the player wanted (position, age, league, squad, nation, minutes, statistics, or a role) | Database filter, most minutes first (or ranked by `sort_by`). With a `role`: best players of that role, then the filters |
| `STATISTICAL_SIMILARITY` | "Players like X" | k-NN statistical similarity |
| `ROLE_SIMILARITY` | "Same role / style as X" | Role similarity (the role of X, or the one asked) |
| `HYBRID_SEARCH` | "Players like X, but <conditions>" | Similarity (by role if a role is given) with the conditions applied to the results |

Similarity searches fetch 300 candidates before applying the conditions, so "like Pedri but under 21 in the
Premier League" still returns results.

## The structured query (`ParsedQuery`)

| Field | Meaning |
|---|---|
| `query_type` | One of the 4 types above |
| `reference_player` | Player name written by the user (resolved to a real player by the backend) |
| `role` | One of the 15 roles (see `player_roles.md`) |
| `position` | `GK`, `DF`, `MF` or `FW` |
| `competition`, `squad`, `nation` | League, squad and 3 letter nation code. Replaced by the real database value, unknown ones are refused |
| `min_age`, `max_age`, `min_minutes` | "under 23" is `max_age` 23, "over 30" is `min_age` 30 |
| `statistics` | Numeric conditions: `{statistic, operator (>= or <=), value}`. "at least 15 goals" is `goals >= 15`, "more than 0.5 goals per 90" is `goals_per90 >= 0.5` |
| `sort_by` | Statistic to rank by, highest first ("best tacklers" is `tkl_won_per90`) |
| `limit` | How many players, default 10 |

The LLM knows all the statistics of the database with their description (from `Data/colunas.md`). A name ending in
`_per90` is per 90 minutes, a name without suffix is a season total (only 16 statistics have a total, see
`Data/colunas.md`). With `statistics` or `sort_by`, a `FILTER` search uses at least 600 minutes unless the user
asks for another value, because per 90 numbers of players with few minutes are not reliable.

## Automatic or manual query type

Both use the same endpoints, with the optional `query_type` field:

- **Automatic**: leave `query_type` empty. The LLM chooses the type.
- **Manual**: send `query_type` (for example from a dropdown in the frontend). The LLM is told to use it and the
  backend forces it, whatever the LLM answers. If the message lacks what the type needs (for example
  `STATISTICAL_SIMILARITY` without a player name) the API answers `422` with a message for the user.

## Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/ai/health` | Can the API reach Ollama? Which supported models are installed and loaded in memory? |
| `POST /api/ai/parse` | Message to the structured query. Returns **only the generated JSON** (`ParsedQuery`), nothing is searched. The model used and the seconds it took are in the headers `X-LLM-Model` and `X-LLM-Seconds` |
| `POST /api/ai/query` | Parse, search, and return the players (`results`), a one sentence `interpretation` of what was searched, and a short LLM `summary` of the players found |
| `GET /api/players/{player_id}/summary` | Scouting summary of one player (see below). Also `/api/players/by-name/{name}/summary` |
| `GET /api/comparison/summary?player_a=...&player_b=...` | Comparison of two players (see below) |

Body of `parse` and `query`:

```json
{ "message": "5 players like Pedri but under 21 in the Premier League", "query_type": null,
  "model": "qwen3", "summarize": true }
```

`query_type` (optional): `FILTER`, `STATISTICAL_SIMILARITY`, `ROLE_SIMILARITY` or `HYBRID_SEARCH`.
`model` (optional): `qwen3`, `gemma3` or `llama3.2`. Default is `OLLAMA_MODEL`.
`summarize` (optional, `query` only): `false` skips the second LLM call, which makes the answer faster.

PowerShell example:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/ai/parse -ContentType "application/json" `
  -Body '{"message": "strikers with at least 15 goals", "model": "qwen3"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/ai/query -ContentType "application/json" `
  -Body '{"message": "best ball winning midfielders in Serie A"}'
Invoke-RestMethod http://localhost:8000/api/ai/health
```

The `interpretation` is written by the code from the validated query, not by the LLM.

## How the parser works (`app/llm/`, `app/services/query_service.py`)

1. `QueryService` loads the real leagues, squads, nation codes and statistics from the database.
2. `build_system_prompt` writes the prompt: query type definitions, field rules, the roles (with a short hint
   each), the leagues, the squads, every statistic with its description, and 9 examples. The examples show every
   field, like the answer expected.
3. `OllamaClient.chat_json` calls Ollama (`/api/chat`) with `temperature 0` and the JSON schema of `ParsedQuery`
   as `format` (structured output), so the model can only write valid JSON with the right fields. In the schema the
   statistic names are a closed list, so the model cannot invent one. The schema must not have `$ref`: Ollama stops
   answering, so `build_json_schema` inlines the references.
4. The answer is validated with Pydantic. Empty strings and `"null"` become `null`.
5. `check_query` replaces league, squad, nation and role by the real database values (ignoring case and
   accents) and refuses unknown ones. It drops repeated conditions and conditions that are always true
   (`>= 0`), and checks that the query has what its type needs.
6. `QueryService` resolves the reference player name to a player (ambiguous name: `409` with the candidates,
   unknown: `404`) and calls the player list (statistic conditions in SQL), the similarity or the role services.
7. Unless `summarize` is false, the LLM writes a 2 or 3 sentence summary of the players found, using only the
   list it is given (no players: the summary is fixed text and the LLM is not called).

Errors: `422` the message is missing something (the text says what), `409` ambiguous player name,
`404` unknown player, `502` the LLM returned an invalid answer (nothing was executed),
`503` Ollama is off or the model is not installed.

## Player summary (`GET /api/players/{player_id}/summary`)

For the player page. It does **not** use the similarity models. The backend gives the LLM only the data of this
player: profile (age, nation, squad, league, minutes), season totals (goals, assists, cards), the dominant and
secondary roles (from the role model), and the statistics used by the roles of the position, each with its value
and its percentile among players of the same position. The LLM returns `profile`, `strengths`, `weaknesses` and
`overall_assessment`. The response also has the roles (from the role model, not written by the LLM), a `note` when
the player has fewer than 600 minutes, and a fixed `disclaimer` saying that statistics do not replace video analysis.
Code: `app/services/player_summary_service.py` and `app/llm/player_summarizer.py`.

## Comparison of two players (`GET /api/comparison/summary`)

For the compare page, only when both players are chosen. Query: `player_a`, `player_b`, optional `squad_a` and
`squad_b` (default is the squad with most minutes) and `model`. The LLM receives the same data as the player summary
for both players (labelled A and B), and the statistics used by the roles of both positions side by side, the
largest percentile differences first. When the positions differ, the LLM is told that each percentile is against a
different group. The LLM returns `overview`, `player_a_advantages`, `player_b_advantages` and `verdict`. The response
also has, for each player, the roles and the `note` (fewer than 600 minutes), and the same `disclaimer`.
The same player at the same squad twice returns `422`. Same code as the player summary (`PlayerComparator`).

## Models

| Alias | Ollama model |
|---|---|
| `qwen3` (default) | `qwen3:4b` |
| `gemma3` | `gemma3:4b` |
| `llama3.2` | `llama3.2:3b` (Llama 3.2 3B Instruct) |

The models are managed by Ollama and stored outside the project, in `C:\Users\<you>\.ollama\models`
(about 2 to 3.5 GB each). They are not in git. Every answer uses structured output (JSON), which also stops
Qwen3 from writing its reasoning in the answer.

Change the default model: edit `Backend/.env`, then restart the API.

```
OLLAMA_MODEL=gemma3
```

Or choose it per request with the `model` field (useful to compare models).
To add a model, add it to `SUPPORTED_LLMS` in `app/core/config.py`.

## Which models are installed and running

Three ways, all show the same:

| How | What it shows |
|---|---|
| `GET /api/ai/health` (or Swagger) | Can the API reach Ollama, the version, and for each of the 3 models `installed` and `loaded` |
| `ollama list` | Every model installed on the PC (name, size, when it was downloaded) |
| `ollama ps` | Only the models loaded in memory right now, on GPU or CPU, and when they will be unloaded |

- **installed**: the model is downloaded and can be used.
- **loaded**: the model is in memory. The next answer is fast. A model that is installed but not loaded is loaded on
  the first request (a few seconds, up to about a minute for a model that was never used), and Ollama unloads the
  one that does not fit when another is requested. Models stay loaded for `OLLAMA_KEEP_ALIVE` (default 10 minutes).
- If `ollama_reachable` is `false`, Ollama is off: turn it on (next section).

## Ollama commands (PowerShell)

```powershell
ollama serve                      # start the server (not needed if the Ollama tray app is running)
ollama list                       # installed models
ollama ps                         # models loaded in memory right now
ollama pull qwen3:4b              # install a model (also: gemma3:4b, llama3.2:3b)
ollama rm llama3:latest           # delete a model (the old llama3 8B is not used, frees 4.7 GB)
ollama run qwen3:4b "hello"       # quick manual test, /bye to leave
ollama stop qwen3:4b              # unload a model from memory, the server keeps running
ollama --version                  # installed version

# Turn Ollama completely off (the tray app starts again at login)
Stop-Process -Name "ollama app", "ollama" -Force
# Turn it on again: open "Ollama" from the Start menu, or run: ollama serve

winget upgrade Ollama.Ollama      # update Ollama (new models can need a recent version)
```

- `OLLAMA_KEEP_ALIVE` in `Backend/.env` (default `10m`) is how long Ollama keeps a model loaded after an answer.
  Use `0` to unload right after each answer.
- To store models on another drive: set the user environment variable `OLLAMA_MODELS` (for example
  `D:\ollama\models`) and restart Ollama. Existing models are not moved automatically.
- Other settings in `.env`: `OLLAMA_URL` (default `http://localhost:11434`) and `OLLAMA_TIMEOUT_SECONDS` (default 120).

## Changing the behaviour

- Prompt, field rules, examples and role hints: top of `app/llm/query_parser.py`. Small models follow the examples
  closely, so a wrong answer is usually fixed by adding an example that looks like the failing request.
- Validation rules: `check_query` in the same file.
- Search behaviour per type: `app/services/query_service.py`.
- Player summary prompt: `app/llm/player_summarizer.py`. Search results summary prompt: `app/llm/result_summarizer.py`.

## Tests

```
python -m pytest tests/test_query_parser.py tests/test_ai_api.py tests/test_summary_api.py
```

They use a fake LLM (`tests/stub_llm.py`), so Ollama does not need to be running.
To try a real model, use Swagger at http://localhost:8000/docs.

## Known limits

- Small models make mistakes, for example inventing a nation for a club, swapping `min_age` and `max_age`, or a
  role that was not asked. Values are always validated, but a plausible wrong value passes. This is what the model
  comparison is for. Qwen3 4B makes the fewest in our tests.
- The first request to a model that is not loaded can take from several seconds to about a minute.
- `sort_by` ranks highest first only (there is no "lowest").
- The dataset is the 2021-2022 season only and has no winger or full-back positions, only GK, DF, MF and FW.
