import type { LlmModel, Position } from '../types/api'

export const PAGE_SIZE = 20
export const SIMILAR_LIMIT = 10

export const POSITIONS: Position[] = ['GK', 'DF', 'MF', 'FW']
export const LEAGUES = ['Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1']

export const LLM_MODELS: { value: LlmModel; label: string }[] = [
  { value: 'qwen3', label: 'Qwen3 4B' },
  { value: 'gemma3', label: 'Gemma 3 4B' },
  { value: 'llama3.2', label: 'Llama 3.2 3B' },
]
export const DEFAULT_LLM_MODEL: LlmModel = 'qwen3'

export const QUERY_TYPES = ['AUTO', 'FILTER', 'STATISTICAL_SIMILARITY', 'ROLE_SIMILARITY', 'HYBRID_SEARCH'] as const
export type QueryTypeOption = (typeof QUERY_TYPES)[number]
