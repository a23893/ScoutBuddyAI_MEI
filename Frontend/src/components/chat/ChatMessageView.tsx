import { Bot } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from '../../hooks/useTranslation'
import type { ChatMessage } from '../../types/chat'
import { playerLink } from '../../utils/links'
import { Loading } from '../common/Loading'
import { PlayerResultCard } from './PlayerResultCard'

/** One message of the conversation: what the user wrote, or the answer of the AI with the players found. */
export function ChatMessageView({ message }: { message: ChatMessage }) {
  const { t } = useTranslation()

  if (message.role === 'user') return <div className="message-user">{message.text}</div>

  return (
    <div className="message-assistant">
      {message.status === 'loading' && <Loading text={t('chat.thinking')} />}

      {message.status === 'error' && (
        <div className="message message-error" style={{ display: 'block' }}>
          <p style={{ margin: 0 }}>{message.error}</p>
          {message.candidates.length > 0 && (
            <>
              <p className="muted">{t('chat.disambiguate')}</p>
              <ul className="candidates">
                {message.candidates.map((candidate) => (
                  <li key={candidate.player_id}>
                    <Link to={playerLink(candidate.player_id)}>{candidate.player_name}</Link>{' '}
                    <span className="muted">({candidate.nation_code}, {t('chat.born', { year: candidate.birth_year })})</span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}

      {message.status === 'done' && <AnswerView message={message} />}
    </div>
  )
}

function AnswerView({ message }: { message: Extract<ChatMessage, { status: 'done' }> }) {
  const { t } = useTranslation()
  const { response } = message

  return (
    <>
      <div className="answer-meta">
        <Bot size={16} />
        <span className="chip">{t(`chat.type.${response.parsed_query.query_type}`)}</span>
        <span className="chip chip-position">{response.model}</span>
        <span className="chip chip-position">{response.seconds} s</span>
      </div>

      {response.summary && <p className="answer-summary">{response.summary}</p>}
      {response.results.length === 0 && !response.summary && <p className="muted">{t('chat.noResults')}</p>}

      {response.reference && (
        <p className="muted answer-reference">
          {t('chat.reference')}:{' '}
          <Link to={playerLink(response.reference.player_id, response.reference.squad_id)}>
            {response.reference.player_name}
          </Link>{' '}
          ({response.reference.squad_name})
        </p>
      )}

      {response.results.length > 0 && (
        <div className="player-grid">
          {response.results.map((player) => (
            <PlayerResultCard key={`${player.player_id}-${player.squad_id}`} player={player} />
          ))}
        </div>
      )}

      <details className="answer-details">
        <summary>{t('chat.interpreted')}</summary>
        <p className="muted">{response.interpretation}</p>
        <pre>{JSON.stringify(response.parsed_query, null, 2)}</pre>
      </details>
    </>
  )
}
