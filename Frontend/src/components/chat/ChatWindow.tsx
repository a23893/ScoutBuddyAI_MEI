import { Bot } from 'lucide-react'
import { useTranslation } from '../../hooks/useTranslation'
import { Card } from '../common/Card'

const EXAMPLES = ['chat.example1', 'chat.example2', 'chat.example3', 'chat.example4']

/** Where the messages will appear. For now it only shows a welcome message and example questions. */
export function ChatWindow({ onExample }: { onExample: (text: string) => void }) {
  const { t } = useTranslation()

  return (
    <Card className="chat-window">
      <div className="bubble">
        <Bot size={16} style={{ verticalAlign: 'text-bottom' }} /> {t('chat.welcome')}
      </div>
      <div>
        <p className="card-hint">{t('chat.examplesTitle')}</p>
        <div className="examples">
          {EXAMPLES.map((key) => (
            <button className="chip example" key={key} onClick={() => onExample(t(key))}>
              {t(key)}
            </button>
          ))}
        </div>
      </div>
    </Card>
  )
}
