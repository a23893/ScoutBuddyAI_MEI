import type { AiQueryResponse, LlmModel, QueryType } from '../types/api'
import { apiPost } from './client'

export interface AiQueryBody {
  message: string
  /** null lets the AI choose the type (automatic mode). */
  query_type: QueryType | null
  model: LlmModel
  summarize: boolean
}

/** The AI understands the message, searches the players and summarizes them. Can take several seconds. */
export const queryPlayers = (body: AiQueryBody) => apiPost<AiQueryResponse>('/api/ai/query', body)
