import { Link } from 'react-router-dom'
import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerEntry } from '../../types/api'
import { playerLink } from '../../utils/links'
import { formatNumber } from '../../utils/format'
import { PositionBadge } from '../common/PositionBadge'

type Row = PlayerEntry & { rank: number; distance: number; role_score?: number }

/** Ranked list of similar players. Shows the role score column only when the rows have one. */
export function SimilarPlayersTable({ players }: { players: Row[] }) {
  const { t } = useTranslation()
  const showRoleScore = players.some((player) => player.role_score !== undefined)

  return (
    <div className="table-wrapper">
      <table className="table">
        <thead>
          <tr>
            <th>{t('col.rank')}</th>
            <th>{t('col.player')}</th>
            <th>{t('col.squad')}</th>
            <th>{t('col.league')}</th>
            <th>{t('col.position')}</th>
            <th className="number">{t('col.age')}</th>
            <th className="number">{t('col.minutes')}</th>
            {showRoleScore && <th className="number">{t('col.roleScore')}</th>}
            <th className="number">{t('col.distance')}</th>
          </tr>
        </thead>
        <tbody>
          {players.map((player) => (
            <tr key={`${player.player_id}-${player.squad_id}`}>
              <td>{player.rank}</td>
              <td>
                <Link to={playerLink(player.player_id, player.squad_id)}>{player.player_name}</Link>
              </td>
              <td>{player.squad_name}</td>
              <td>{player.competition_name}</td>
              <td>
                <PositionBadge position={player.position_primary} raw={player.position} short />
              </td>
              <td className="number">{player.age}</td>
              <td className="number">{player.minutes}</td>
              {showRoleScore && <td className="number">{formatNumber(player.role_score ?? 0)}</td>}
              <td className="number">{formatNumber(player.distance)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
