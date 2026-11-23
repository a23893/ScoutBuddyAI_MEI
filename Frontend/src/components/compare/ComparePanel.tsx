import { PlayerProfile } from '../player/PlayerProfile'
import { PlayerSearchBar } from '../players/PlayerSearchBar'
import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerEntry } from '../../types/api'

interface Props {
  playerId: string | null
  squadId: string | null
  onSelect: (player: PlayerEntry) => void
  onSquadChange: (squadId: string) => void
}

/** One side of the compare page: a search bar and a smaller player profile. */
export function ComparePanel({ playerId, squadId, onSelect, onSquadChange }: Props) {
  const { t } = useTranslation()

  return (
    <div className="compare-panel">
      <PlayerSearchBar placeholder={t('compare.searchPlaceholder')} onSelect={onSelect} />
      {playerId ? (
        <PlayerProfile key={playerId} playerId={playerId} squadId={squadId ?? undefined} compact onSquadChange={onSquadChange} />
      ) : (
        <div className="message">{t('compare.empty')}</div>
      )}
    </div>
  )
}
