// Shapes of the API responses (see the Pydantic schemas in Backend/app/schemas).

export type Position = 'GK' | 'DF' | 'MF' | 'FW'
export type LlmModel = 'qwen3' | 'gemma3' | 'llama3.2'

export interface PlayerEntry {
  player_id: string
  player_name: string
  nation_code: string
  birth_year: number
  squad_id: string
  squad_name: string
  competition_name: string
  position: string
  position_primary: Position
  age: number
  minutes: number
}

/** A player of the list, with the statistics that were asked for. */
export interface PlayerListItem extends PlayerEntry {
  statistics: Record<string, number>
}

export interface PlayerListResponse {
  total: number
  page: number
  page_size: number
  items: PlayerListItem[]
}

export interface PlayerSquadInfo {
  squad_id: string
  squad_name: string
  competition_name: string
  position: string
  position_primary: Position
  position_secondary: Position | null
  age: number
  matches_played: number
  starts: number
  minutes: number
  nineties: number
}

export interface PlayerDetail {
  player_id: string
  player_name: string
  nation_code: string
  birth_year: number
  squads: PlayerSquadInfo[]
}

export interface PlayerStatistics {
  player_id: string
  player_name: string
  squad_id: string
  squad_name: string
  competition_name: string
  minutes: number
  statistics: Record<string, number>
}

export interface StatisticPercentile {
  value: number
  percentile: number
}

export interface PlayerPercentiles {
  player: PlayerEntry
  reference_group: string
  reference_size: number
  percentiles: Record<string, StatisticPercentile>
}

export interface SimilarPlayer extends PlayerEntry {
  rank: number
  distance: number
}

export interface SimilarPlayersResponse {
  reference: PlayerEntry
  similar_players: SimilarPlayer[]
}

export interface RoleScore {
  role: string
  score: number
}

export interface PlayerRoles {
  player: PlayerEntry
  status: 'ok' | 'insufficient_data'
  message: string | null
  dominant_role: RoleScore | null
  secondary_roles: RoleScore[]
  roles: RoleScore[]
}

export interface SimilarRolePlayer extends PlayerEntry {
  rank: number
  role_score: number
  distance: number
}

export interface SimilarByRoleResponse {
  reference: PlayerEntry
  role: string
  reference_role_score: number
  similar_players: SimilarRolePlayer[]
}

export interface PlayerSummary {
  player: PlayerEntry
  model: string
  seconds: number
  summary: { profile: string; strengths: string[]; weaknesses: string[]; overall_assessment: string }
  dominant_role: RoleScore | null
  secondary_roles: RoleScore[]
  note: string | null
  disclaimer: string
}

// AI comparison of two players (GET /api/comparison/summary)

export interface ComparedPlayer {
  player: PlayerEntry
  dominant_role: RoleScore | null
  secondary_roles: RoleScore[]
  note: string | null
}

export interface PlayerComparison {
  player_a: ComparedPlayer
  player_b: ComparedPlayer
  model: string
  seconds: number
  comparison: { overview: string; player_a_advantages: string[]; player_b_advantages: string[]; verdict: string }
  disclaimer: string
}

// AI search (POST /api/ai/query)

export type QueryType = 'FILTER' | 'STATISTICAL_SIMILARITY' | 'ROLE_SIMILARITY' | 'HYBRID_SEARCH'

export interface StatCondition {
  statistic: string
  operator: '>=' | '<='
  value: number
}

export interface ParsedQuery {
  query_type: QueryType
  reference_player: string | null
  role: string | null
  position: Position | null
  competition: string | null
  squad: string | null
  nation: string | null
  min_age: number | null
  max_age: number | null
  min_minutes: number | null
  statistics: StatCondition[]
  sort_by: string | null
  limit: number
}

export interface QueryResultPlayer extends PlayerEntry {
  rank: number
  distance: number | null
  role_score: number | null
}

export interface AiQueryResponse {
  message: string
  model: string
  seconds: number
  parsed_query: ParsedQuery
  interpretation: string
  summary: string | null
  reference: PlayerEntry | null
  results: QueryResultPlayer[]
}

/** A player that matches an ambiguous name (the API answers 409 with the candidates). */
export interface PlayerCandidate {
  player_id: string
  player_name: string
  nation_code: string
  birth_year: number
}
