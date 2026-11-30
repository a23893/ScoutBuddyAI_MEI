import { useState } from 'react'
import { getComparisonSummary } from '../../api/players'
import { DEFAULT_LLM_MODEL } from '../../config/constants'
import { useApi } from '../../hooks/useApi'
import { useLocalStorage } from '../../hooks/useLocalStorage'
import { useTranslation } from '../../hooks/useTranslation'
import type { ComparedPlayer, LlmModel } from '../../types/api'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'
import { BulletList, SummaryControls } from '../player/SummaryPanel'

interface Props {
  playerA: string
  squadA?: string
  playerB: string
  squadB?: string
}

/**
 * Comparison of the two players written by the local LLM. Same controls as the summary of one player:
 * with "generate automatically" off the LLM is only used when the user asks.
 */
export function ComparisonSummaryPanel({ playerA, squadA, playerB, squadB }: Props) {
  const { t } = useTranslation()
  const [model, setModel] = useState<LlmModel>(DEFAULT_LLM_MODEL)
  const [auto, setAuto] = useLocalStorage('summary-auto', true) // same setting as the summary of one player
  const key = `${playerA}-${squadA ?? ''}-${playerB}-${squadB ?? ''}`
  const [requestedKey, setRequestedKey] = useState<string | null>(null) // the pair asked for by hand
  const enabled = auto || requestedKey === key

  const { data, loading, error, reload } = useApi(
    enabled ? () => getComparisonSummary(playerA, squadA, playerB, squadB, model) : null,
    [playerA, squadA, playerB, squadB, model, enabled],
  )

  const ask = () => (enabled ? reload() : setRequestedKey(key))

  // Two squads of the same player have the same name, so the squad tells them apart.
  const sameName = data && data.player_a.player.player_name === data.player_b.player.player_name
  const nameOf = (item: ComparedPlayer) => (sameName ? `${item.player.player_name} (${item.player.squad_name})` : item.player.player_name)

  const controls = (
    <SummaryControls
      auto={auto}
      onAutoChange={setAuto}
      model={model}
      onModelChange={setModel}
      enabled={enabled}
      loading={loading}
      onAsk={ask}
      generateLabel={t('compare.generate')}
    />
  )

  return (
    <Card title={t('compare.summary')} actions={controls}>
      {!enabled && <div className="message">{t('compare.off')}</div>}
      {loading && <Loading text={t('compare.generating')} />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {data && !loading && (
        <>
          {[data.player_a, data.player_b].map((item) =>
            item.note ? (
              <div key={nameOf(item)} className="message">
                {nameOf(item)}: {item.note}
              </div>
            ) : null,
          )}
          <div className="summary-section">
            <h3>{t('compare.overview')}</h3>
            <p style={{ margin: 0 }}>{data.comparison.overview}</p>
          </div>
          <BulletList
            title={t('compare.advantages', { name: nameOf(data.player_a) })}
            items={data.comparison.player_a_advantages}
            emptyText={t('summary.none')}
          />
          <BulletList
            title={t('compare.advantages', { name: nameOf(data.player_b) })}
            items={data.comparison.player_b_advantages}
            emptyText={t('summary.none')}
          />
          <div className="summary-section">
            <h3>{t('compare.verdict')}</h3>
            <p style={{ margin: 0 }}>{data.comparison.verdict}</p>
          </div>
          <p className="summary-footer">
            {t('summary.generatedBy', { model: data.model, seconds: data.seconds })}. {t('summary.disclaimer')}
          </p>
        </>
      )}
    </Card>
  )
}
