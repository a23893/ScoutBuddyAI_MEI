import { Bot } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useChat } from '../../context/ChatContext'
import { useTranslation } from '../../hooks/useTranslation'
import { ChatMessageView } from './ChatMessageView'

const EXAMPLES = ['chat.example1', 'chat.example2', 'chat.example3', 'chat.example4']

/** The conversation. Without messages it shows a welcome text and examples to try. */
export function ChatMessageList({ onExample }: { onExample: (text: string) => void }) {
  const { t } = useTranslation()
  const { messages } = useChat()
  const end = useRef<HTMLDivElement>(null)

  // Show the newest message. Also runs when the user comes back to the page.
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [messages])

  return (
    <div className="chat-messages">
      {messages.length === 0 && (
        <div className="chat-welcome">
          <Bot size={32} />
          <p>{t('chat.welcome')}</p>
          <p className="muted">{t('chat.examplesTitle')}</p>
          <div className="examples">
            {EXAMPLES.map((key) => (
              <button className="chip example" key={key} onClick={() => onExample(t(key))}>
                {t(key)}
              </button>
            ))}
          </div>
        </div>
      )}
      {messages.map((message) => (
        <ChatMessageView key={message.id} message={message} />
      ))}
      <div ref={end} />
    </div>
  )
}
