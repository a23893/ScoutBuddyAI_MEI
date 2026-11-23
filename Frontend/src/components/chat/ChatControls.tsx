import { LLM_MODELS, QUERY_TYPES, type QueryTypeOption } from '../../config/constants'
import { useTranslation } from '../../hooks/useTranslation'
import type { LlmModel } from '../../types/api'
import { Card } from '../common/Card'

interface Props {
  model: LlmModel
  onModelChange: (model: LlmModel) => void
  queryType: QueryTypeOption
  onQueryTypeChange: (queryType: QueryTypeOption) => void
  summarize: boolean
  onSummarizeChange: (summarize: boolean) => void
}

/** Model, query type (automatic or chosen by the user) and the option to summarize the results. */
export function ChatControls({ model, onModelChange, queryType, onQueryTypeChange, summarize, onSummarizeChange }: Props) {
  const { t } = useTranslation()

  return (
    <Card>
      <div className="chat-controls">
        <div className="field">
          <label>{t('chat.model')}</label>
          <select className="select" value={model} onChange={(event) => onModelChange(event.target.value as LlmModel)}>
            {LLM_MODELS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label>{t('chat.queryType')}</label>
          <select className="select" value={queryType} onChange={(event) => onQueryTypeChange(event.target.value as QueryTypeOption)}>
            {QUERY_TYPES.map((type) => (
              <option key={type} value={type}>
                {t(`chat.type.${type}`)}
              </option>
            ))}
          </select>
        </div>
        <label className="toggle">
          <input type="checkbox" checked={summarize} onChange={(event) => onSummarizeChange(event.target.checked)} />
          {t('chat.summarize')}
        </label>
      </div>
      <p className="card-hint">{t(`chat.hint.${queryType}`)}</p>
    </Card>
  )
}
