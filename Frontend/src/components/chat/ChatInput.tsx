import { Send } from 'lucide-react'
import type { KeyboardEvent } from 'react'
import { useTranslation } from '../../hooks/useTranslation'

interface Props {
  value: string
  onChange: (value: string) => void
  onSend: () => void
  disabled: boolean
}

/** Message box. Enter sends the message, Shift+Enter adds a new line. */
export function ChatInput({ value, onChange, onSend, disabled }: Props) {
  const { t } = useTranslation()

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      onSend()
    }
  }

  return (
    <div className="chat-composer">
      <textarea
        className="input"
        rows={2}
        value={value}
        placeholder={t('chat.placeholder')}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
      />
      <button className="btn btn-primary" onClick={onSend} disabled={disabled || !value.trim()}>
        <Send size={16} /> {t('chat.send')}
      </button>
    </div>
  )
}
