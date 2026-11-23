import type { AiQueryResponse, PlayerCandidate } from './api'

export type ChatMessage =
  | { id: string; role: 'user'; text: string }
  | { id: string; role: 'assistant'; status: 'loading' }
  | { id: string; role: 'assistant'; status: 'done'; response: AiQueryResponse }
  | { id: string; role: 'assistant'; status: 'error'; error: string; candidates: PlayerCandidate[] }
