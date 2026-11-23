import { getPercentiles } from '../../api/players'
import { ROLES } from '../../config/roles'
import { useApi } from '../../hooks/useApi'
import { useTranslation } from '../../hooks/useTranslation'
import type { Position } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { Loading } from '../common/Loading'

interface Props {
  playerId: string
  squadId: string
  position: Position
  role: string
}

/** The 3 attributes that define a role, with the percentile of the player in each one. */
export function KeyAttributes({ playerId, squadId, position, role }: Props) {
  const { t } = useTranslation()
  const attributes = ROLES[position][role] ?? []
  const { data, loading } = useApi(
    attributes.length ? () => getPercentiles(playerId, squadId, attributes, position) : null,
    [playerId, squadId, position, role],
  )

  if (attributes.length === 0) return null
  const ready = data !== null && !loading && attributes.every((name) => data.percentiles[name] !== undefined)

  return (
    <div className="key-attributes">
      <h3>{t('roles.keyAttributes', { role: t(`role.${role}`) })}</h3>
      {!ready && <Loading />}
      {ready && (
        <div className="key-attribute-grid">
          {attributes.map((name) => {
            const { percentile, value } = data.percentiles[name]
            return (
              <div className="key-attribute" key={name}>
                <div className="key-attribute-top">
                  <span className="key-attribute-label">{t(`attr.${name}`)}</span>
                  <span className="chip chip-highlight">{t('roles.topPercent', { value: Math.max(1, Math.round(100 - percentile)) })}</span>
                </div>
                <div className="key-attribute-value">
                  {formatNumber(percentile)} <span>{t('roles.percentile')}</span>
                </div>
                <div className="role-bar">
                  <span style={{ width: `${percentile}%` }} />
                </div>
                <div className="stat-name">{formatNumber(value)} ({name})</div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
