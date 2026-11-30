import { useSearchParams } from 'react-router-dom'
import { ComparePanel } from '../components/compare/ComparePanel'
import { ComparisonSummaryPanel } from '../components/compare/ComparisonSummaryPanel'
import { useTranslation } from '../hooks/useTranslation'
import type { PlayerEntry } from '../types/api'

type Side = 'left' | 'right'

/** Two player profiles side by side. The players are kept in the URL, so the page can be shared. */
export function ComparePage() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()

  function setPlayer(side: Side, playerId: string, squadId?: string) {
    const next = new URLSearchParams(params)
    next.set(side, playerId)
    if (squadId) next.set(`${side}Squad`, squadId)
    else next.delete(`${side}Squad`)
    setParams(next)
  }

  const panel = (side: Side) => (
    <ComparePanel
      playerId={params.get(side)}
      squadId={params.get(`${side}Squad`)}
      onSelect={(player: PlayerEntry) => setPlayer(side, player.player_id, player.squad_id)}
      onSquadChange={(squadId) => setPlayer(side, params.get(side) ?? '', squadId)}
    />
  )
  // The AI comparison only runs when both sides have a player.
  const left = params.get('left')
  const right = params.get('right')

  return (
    <div className="page" style={{ maxWidth: 'none' }}>
      <h1 className="page-title">{t('compare.title')}</h1>
      <div className="compare-grid">
        {panel('left')}
        {panel('right')}
      </div>
      {left && right && (
        <div style={{ marginTop: 16 }}>
          <ComparisonSummaryPanel
            playerA={left}
            squadA={params.get('leftSquad') ?? undefined}
            playerB={right}
            squadB={params.get('rightSquad') ?? undefined}
          />
        </div>
      )}
    </div>
  )
}
