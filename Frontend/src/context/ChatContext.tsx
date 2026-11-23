import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { queryPlayers } from '../api/ai'
import { ApiError } from '../api/client'
import { DEFAULT_LLM_MODEL, type QueryTypeOption } from '../config/constants'
import type { LlmModel } from '../types/api'
import type { ChatMessage } from '../types/chat'

interface Chat {
  messages: ChatMessage[]
  loading: boolean
  model: LlmModel
  setModel: (model: LlmModel) => void
  queryType: QueryTypeOption
  setQueryType: (queryType: QueryTypeOption) => void
  summarize: boolean
  setSummarize: (summarize: boolean) => void
  send: (text: string) => Promise<void>
  clear: () => void
}

const ChatContext = createContext<Chat | null>(null)

const MESSAGES_KEY = 'chat-messages'

function readMessages(): ChatMessage[] {
  try {
    return JSON.parse(sessionStorage.getItem(MESSAGES_KEY) ?? '[]') as ChatMessage[]
  } catch {
    return []
  }
}

const newId = () => `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`

/**
 * The conversation lives here, above the pages, so it is still there when the user opens a player
 * and comes back. A request that is still running keeps going and its answer is stored too.
 */
export function ChatProvider({ children }: { children: ReactNode }) {
  const [messages, setMessages] = useState<ChatMessage[]>(readMessages)
  const [model, setModel] = useState<LlmModel>(DEFAULT_LLM_MODEL)
  const [queryType, setQueryType] = useState<QueryTypeOption>('AUTO')
  const [summarize, setSummarize] = useState(true)

  useEffect(() => {
    const finished = messages.filter((message) => !(message.role === 'assistant' && message.status === 'loading'))
    sessionStorage.setItem(MESSAGES_KEY, JSON.stringify(finished))
  }, [messages])

  const loading = messages.some((message) => message.role === 'assistant' && message.status === 'loading')

  const send = useCallback(
    async (text: string) => {
      const message = text.trim()
      if (!message || loading) return

      const loadingId = newId()
      const replaceLoading = (answer: ChatMessage) =>
        setMessages((current) => current.map((item) => (item.id === loadingId ? answer : item)))

      setMessages((current) => [
        ...current,
        { id: newId(), role: 'user', text: message },
        { id: loadingId, role: 'assistant', status: 'loading' },
      ])
      try {
        const response = await queryPlayers({
          message,
          query_type: queryType === 'AUTO' ? null : queryType,
          model,
          summarize,
        })
        replaceLoading({ id: loadingId, role: 'assistant', status: 'done', response })
      } catch (error) {
        const failure = error as Error
        const candidates = error instanceof ApiError ? error.candidates : []
        replaceLoading({ id: loadingId, role: 'assistant', status: 'error', error: failure.message, candidates })
      }
    },
    [loading, model, queryType, summarize],
  )

  const clear = useCallback(() => setMessages([]), [])

  return (
    <ChatContext.Provider
      value={{ messages, loading, model, setModel, queryType, setQueryType, summarize, setSummarize, send, clear }}
    >
      {children}
    </ChatContext.Provider>
  )
}

export function useChat(): Chat {
  const chat = useContext(ChatContext)
  if (!chat) throw new Error('useChat must be used inside ChatProvider')
  return chat
}
