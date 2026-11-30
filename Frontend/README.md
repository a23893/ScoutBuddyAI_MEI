# ScoutBuddy AI - Frontend

React + TypeScript (Vite). Libraries: `react-router-dom` (pages), `recharts` (radar chart), `lucide-react` (icons).
Styling is plain CSS with variables (light and dark theme). Texts are in English (default), Portuguese and Spanish.

## Run

The backend must be running on port 8000 (see `../Backend/README.md`).

```powershell
cd Frontend
npm install        # only the first time
npm run dev        # http://localhost:5173
npm run build      # type check + production build in dist/
```

The dev server sends `/api` and `/health` to the backend (`vite.config.ts`), so there are no CORS problems.

## Pages

| Route | Page |
|---|---|
| `/players` | Player search: search bar with suggestions, filters, paginated list |
| `/player/:playerId` | Player details: photo, general statistics, Attribute Analysis Polygon, detailed statistics, similar players by statistics, roles, similar players by role, AI summary (model dropdown and refresh) |
| `/compare?left=<id>&right=<id>` | Two reduced player profiles side by side, each with its own search bar. When both players are chosen, an AI comparison at the bottom (same controls as the AI summary) |
| `/chat` | AI chat. Design only, not connected to the backend yet |

## Folders (`src/`)

| Folder | What is inside |
|---|---|
| `pages/` | One file per page, they only put components together |
| `components/layout/` | Header, collapsible sidebar and the page layout |
| `components/common/` | Small pieces used everywhere: Card, Loading, ErrorMessage, Pagination, PlayerAvatar |
| `components/players/` | Search bar with suggestions, filters, players table |
| `components/player/` | Sections of a player profile (overview, radar, statistics, roles, similar players, summary) |
| `components/compare/`, `components/chat/` | Pieces of the compare and chat pages |
| `api/` | `client.ts` (fetch wrapper) and `players.ts` (one function per endpoint) |
| `types/` | TypeScript types of the API responses |
| `hooks/` | `useApi` (load data with loading and error), `useDebounce`, `useTranslation` |
| `context/` | Theme and language, remembered in the browser |
| `i18n/` | `en.ts` (all texts), `pt.ts`, `es.ts` (must have the same keys, the compiler checks it) |
| `config/` | Radar attributes per position, statistic groups, constants (leagues, models...) |
| `data/` | `statDescriptions.ts`, generated from `Data/colunas.md` |
| `styles/` | `theme.css` (colors), `base.css`, `layout.css`, `pages.css` |

## Changing things

- **Radar attributes of a position**: `src/config/attributes.ts`. For a new attribute add its text `attr.<name>` in the 3 language files.
  The chart shows the percentile compared with players of the same position (endpoint `/api/players/{id}/percentiles`).
- **A new language**: add a file like `pt.ts`, register it in `src/i18n/index.ts` and add it to `LANGUAGES`.
- **Statistic descriptions** (the English text in the detailed statistics): `node scripts/generate-stat-descriptions.mjs`
  after the columns of the database change.
- **LLM models in the dropdowns**: `LLM_MODELS` in `src/config/constants.ts`.
