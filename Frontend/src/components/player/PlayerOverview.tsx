import { Card } from '../common/Card'
import { PlayerAvatar } from '../common/PlayerAvatar'
import { PositionBadge } from '../common/PositionBadge'
import { GENERAL_STATS } from '../../config/attributes'
import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerDetail, PlayerSquadInfo } from '../../types/api'
import { formatNumber } from '../../utils/format'

interface Props {
  detail: PlayerDetail
  squad: PlayerSquadInfo
  /** All statistics of the player at this squad, null while they load. */
  statistics: Record<string, number> | null
  onSquadChange: (squadId: string) => void
}

/** Photo, main information and the general statistics next to it. */
export function PlayerOverview({ detail, squad, statistics, onSquadChange }: Props) {
  const { t } = useTranslation()

  const tiles = [
    { label: t('stat.matches'), value: squad.matches_played },
    { label: t('stat.starts'), value: squad.starts },
    { label: t('stat.minutes'), value: squad.minutes },
    ...GENERAL_STATS.map(({ key, label }) => ({ label: t(label), value: statistics?.[key] })),
  ]

  return (
    <Card>
      <div className="profile-main">
        <PlayerAvatar />
        <div className="profile-info">
          <h1 className="profile-name">{detail.player_name}</h1>
          <div className="profile-meta">
            <span>{t('info.nation')}: {detail.nation_code}</span>
            <span>{t('info.age')}: {squad.age}</span>
            <span>{t('info.league')}: {squad.competition_name}</span>
            <span className="meta-badges">
              {t('info.position')}: <PositionBadge position={squad.position_primary} raw={squad.position} />
              {squad.position_secondary && <PositionBadge position={squad.position_secondary} raw={squad.position} />}
            </span>
          </div>
          {detail.squads.length > 1 ? (
            <div className="field" style={{ maxWidth: 260 }}>
              <label>{t('details.squad')}</label>
              <select className="select" value={squad.squad_id} onChange={(event) => onSquadChange(event.target.value)}>
                {detail.squads.map((item) => (
                  <option key={item.squad_id} value={item.squad_id}>
                    {item.squad_name} ({item.minutes} {t('common.minutesShort')})
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="profile-meta">
              <span>{t('info.squad')}: {squad.squad_name}</span>
            </div>
          )}
        </div>
      </div>

      <div className="stat-tiles">
        {tiles.map((tile) => (
          <div className="stat-tile" key={tile.label}>
            <div className="value">{tile.value === undefined ? '-' : formatNumber(tile.value)}</div>
            <div className="label">{tile.label}</div>
          </div>
        ))}
      </div>
    </Card>
  )
}
