import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import { ChatInput } from '../components/chat/ChatInput'
import { ChatMessageList } from '../components/chat/ChatMessageList'
import { ChatSettings } from '../components/chat/ChatSettings'
import { useChat } from '../context/ChatContext'
import { useTranslation } from '../hooks/useTranslation'

/** AI chat: the user describes the player in words and the AI finds players in the database. */
export function ChatPage() {
  const { t } = useTranslation()
  const { messages, loading, send, clear } = useChat()
  const [draft, setDraft] = useState('')

  function sendDraft() {
    void send(draft)
    setDraft('')
  }

  return (
    <div className="page chat-page">
      <div className="page-header">
        <div>
          <h1 className="page-title">{t('chat.title')}</h1>
          <p className="muted" style={{ margin: '6px 0 0' }}>{t('chat.subtitle')}</p>
        </div>
        <button className="btn" onClick={clear} disabled={messages.length === 0 || loading}>
          <Trash2 size={16} /> {t('chat.clear')}
        </button>
      </div>

      <div className="chat-layout">
        <ChatSettings />
        <section className="card chat-main">
          <ChatMessageList onExample={setDraft} />
          <ChatInput value={draft} onChange={setDraft} onSend={sendDraft} disabled={loading} />
        </section>
      </div>
    </div>
  )
}
