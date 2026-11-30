import { RefreshCw, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { getSummary } from '../../api/players'
import { DEFAULT_LLM_MODEL, LLM_MODELS } from '../../config/constants'
import { useApi } from '../../hooks/useApi'
import { useLocalStorage } from '../../hooks/useLocalStorage'
import { useTranslation } from '../../hooks/useTranslation'
import type { LlmModel } from '../../types/api'
import { Card } from '../common/Card'
import { Switch } from '../common/Switch'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'

export function BulletList({ title, items, emptyText }: { title: string; items: string[]; emptyText: string }) {
  return (
    <div className="summary-section">
      <h3>{title}</h3>
      {items.length === 0 ? <span className="muted">{emptyText}</span> : <ul>{items.map((item) => <li key={item}>{item}</li>)}</ul>}
    </div>
  )
}

interface ControlsProps {
  auto: boolean
  onAutoChange: (value: boolean) => void
  model: LlmModel
  onModelChange: (model: LlmModel) => void
  enabled: boolean
  loading: boolean
  onAsk: () => void
  generateLabel: string
}

/** Switch "generate automatically", model and Generate / Refresh button. Shared with the comparison of two players. */
export function SummaryControls({ auto, onAutoChange, model, onModelChange, enabled, loading, onAsk, generateLabel }: ControlsProps) {
  const { t } = useTranslation()
  return (
    <div className="summary-controls">
      <Switch checked={auto} onChange={onAutoChange} label={t('summary.auto')} title={t('summary.autoHint')} />
      <select className="select" value={model} onChange={(event) => onModelChange(event.target.value as LlmModel)} aria-label={t('summary.model')} title={t('summary.model')}>
        {LLM_MODELS.map((item) => (
          <option key={item.value} value={item.value}>
            {item.label}
          </option>
        ))}
      </select>
      <button className={enabled ? 'btn' : 'btn btn-primary'} onClick={onAsk} disabled={loading}>
        {enabled ? <RefreshCw size={16} /> : <Sparkles size={16} />} {enabled ? t('summary.refresh') : generateLabel}
      </button>
    </div>
  )
}

/**
 * Scouting summary written by the local LLM. The user can choose the model and ask for a new one.
 * With "generate automatically" off the LLM is not used when the page opens, only when the user asks.
 */
export function SummaryPanel({ playerId, squadId }: { playerId: string; squadId: string }) {
  const { t } = useTranslation()
  const [model, setModel] = useState<LlmModel>(DEFAULT_LLM_MODEL)
  const [auto, setAuto] = useLocalStorage('summary-auto', true) // remembered in the browser
  const key = `${playerId}-${squadId}`
  const [requestedKey, setRequestedKey] = useState<string | null>(null) // the player asked for by hand
  const enabled = auto || requestedKey === key

  const { data, loading, error, reload } = useApi(
    enabled ? () => getSummary(playerId, squadId, model) : null,
    [playerId, squadId, model, enabled],
  )

  const ask = () => (enabled ? reload() : setRequestedKey(key))

  const controls = (
    <SummaryControls
      auto={auto}
      onAutoChange={setAuto}
      model={model}
      onModelChange={setModel}
      enabled={enabled}
      loading={loading}
      onAsk={ask}
      generateLabel={t('summary.generate')}
    />
  )

  return (
    <Card title={t('details.summary')} actions={controls}>
      {!enabled && <div className="message">{t('summary.off')}</div>}
      {loading && <Loading text={t('summary.generating')} />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {data && !loading && (
        <>
          {data.note && <div className="message">{data.note}</div>}
          <div className="summary-section">
            <h3>{t('summary.profile')}</h3>
            <p style={{ margin: 0 }}>{data.summary.profile}</p>
          </div>
          <BulletList title={t('summary.strengths')} items={data.summary.strengths} emptyText={t('summary.none')} />
          <BulletList title={t('summary.weaknesses')} items={data.summary.weaknesses} emptyText={t('summary.none')} />
          <div className="summary-section">
            <h3>{t('summary.overall')}</h3>
            <p style={{ margin: 0 }}>{data.summary.overall_assessment}</p>
          </div>
          <p className="summary-footer">
            {t('summary.generatedBy', { model: data.model, seconds: data.seconds })}. {t('summary.disclaimer')}
          </p>
        </>
      )}
    </Card>
  )
}
