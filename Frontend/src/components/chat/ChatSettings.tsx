import { LLM_MODELS, QUERY_TYPES } from '../../config/constants'
import { useChat } from '../../context/ChatContext'
import { useTranslation } from '../../hooks/useTranslation'
import type { LlmModel } from '../../types/api'
import { Switch } from '../common/Switch'

/** One compact bar: which model answers, and if the type of search is chosen by the AI or by the user. */
export function ChatSettings() {
  const { t } = useTranslation()
  const { model, setModel, queryType, setQueryType, summarize, setSummarize } = useChat()

  return (
    <section className="card chat-settings">
      <div className="chat-settings-row">
        <div className="field">
          <label>{t('chat.model')}</label>
          <select className="select" value={model} onChange={(event) => setModel(event.target.value as LlmModel)}>
            {LLM_MODELS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label>{t('chat.queryType')}</label>
          <div className="segmented wrap">
            {QUERY_TYPES.map((type) => (
              <button
                key={type}
                className={type === queryType ? 'active' : ''}
                title={`${t(`chat.type.${type}`)}: ${t(`chat.hint.${type}`)}`}
                onClick={() => setQueryType(type)}
              >
                {t(`chat.short.${type}`)}
              </button>
            ))}
          </div>
        </div>

        <Switch checked={summarize} onChange={setSummarize} label={t('chat.summarize')} />
      </div>
      <p className="card-hint">
        <strong>{t(`chat.type.${queryType}`)}:</strong> {t(`chat.hint.${queryType}`)}
      </p>
    </section>
  )
}
