import type {
  LlmModel, PlayerComparison, PlayerDetail, PlayerListResponse, PlayerPercentiles, PlayerRoles, PlayerStatistics, PlayerSummary,
  Position, SimilarByRoleResponse, SimilarPlayersResponse,
} from '../types/api'
import { apiGet } from './client'

export interface PlayerFilters {
  search?: string
  position?: Position | ''
  competition?: string
  squad?: string
  nation?: string
  min_age?: number | ''
  max_age?: number | ''
  min_minutes?: number | ''
}

const base = (playerId: string) => `/api/players/${encodeURIComponent(playerId)}`

export interface ListOptions {
  /** Column to sort by: one of the columns of the list or any statistic. */
  sortBy?: string
  sortDir?: 'asc' | 'desc'
  /** Statistics added to every player of the list. */
  statistics?: string[]
}

export const searchPlayers = (filters: PlayerFilters, page: number, pageSize: number, options: ListOptions = {}) =>
  apiGet<PlayerListResponse>('/api/players', {
    ...filters,
    page,
    page_size: pageSize,
    sort_by: options.sortBy,
    sort_dir: options.sortDir,
    statistics: options.statistics,
  })

export const getPlayer = (playerId: string) => apiGet<PlayerDetail>(base(playerId))

export const getStatistics = (playerId: string, squadId?: string) =>
  apiGet<PlayerStatistics>(`${base(playerId)}/statistics`, { squad_id: squadId })

export const getPercentiles = (playerId: string, squadId: string | undefined, statistics: string[], position?: Position) =>
  apiGet<PlayerPercentiles>(`${base(playerId)}/percentiles`, { squad_id: squadId, statistics, position })

export const getSimilarByStatistics = (playerId: string, squadId: string | undefined, limit = 10) =>
  apiGet<SimilarPlayersResponse>(`${base(playerId)}/similar/statistics`, { squad_id: squadId, limit })

export const getRoles = (playerId: string, squadId?: string) =>
  apiGet<PlayerRoles>(`${base(playerId)}/roles`, { squad_id: squadId })

export const getSimilarByRole = (playerId: string, squadId: string | undefined, role?: string, limit = 10) =>
  apiGet<SimilarByRoleResponse>(`${base(playerId)}/similar/roles`, { squad_id: squadId, role, limit })

export const getSummary = (playerId: string, squadId: string | undefined, model: LlmModel) =>
  apiGet<PlayerSummary>(`${base(playerId)}/summary`, { squad_id: squadId, model })

export const getComparisonSummary = (
  playerA: string, squadA: string | undefined, playerB: string, squadB: string | undefined, model: LlmModel,
) =>
  apiGet<PlayerComparison>('/api/comparison/summary', {
    player_a: playerA, squad_a: squadA, player_b: playerB, squad_b: squadB, model,
  })
