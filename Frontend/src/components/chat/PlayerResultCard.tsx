import { Link } from 'react-router-dom'
import { useTranslation } from '../../hooks/useTranslation'
import type { QueryResultPlayer } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { playerLink } from '../../utils/links'
import { PlayerAvatar } from '../common/PlayerAvatar'
import { PositionBadge } from '../common/PositionBadge'

/** A player found by the AI. The whole card opens the profile of the player. */
export function PlayerResultCard({ player }: { player: QueryResultPlayer }) {
  const { t } = useTranslation()

  return (
    <Link className="player-card" to={playerLink(player.player_id, player.squad_id)}>
      <PlayerAvatar small />
      <div className="player-card-body">
        <div className="player-card-name">
          <span className="rank">#{player.rank}</span> {player.player_name}
        </div>
        <div className="muted">
          {player.squad_name} · {player.competition_name}
        </div>
        <div className="player-card-tags">
          <PositionBadge position={player.position_primary} raw={player.position} />
          <span className="chip">{player.age}</span>
          <span className="chip">{player.nation_code}</span>
          <span className="chip">{player.minutes} {t('common.minutesShort')}</span>
        </div>
        {(player.role_score !== null || player.distance !== null) && (
          <div className="player-card-metrics muted">
            {player.role_score !== null && <span>{t('chat.metricRole')}: {formatNumber(player.role_score)}</span>}
            {player.distance !== null && <span>{t('chat.metricDistance')}: {formatNumber(player.distance)}</span>}
          </div>
        )}
      </div>
    </Link>
  )
}
