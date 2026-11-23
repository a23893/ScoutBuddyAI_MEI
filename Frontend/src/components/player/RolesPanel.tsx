import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerRoles } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'
import { KeyAttributes } from './KeyAttributes'

interface Props {
  playerId: string
  squadId: string
  roles: PlayerRoles | null
  loading: boolean
  error: string | null
  onRetry: () => void
}

/** Dominant and secondary roles, the key attributes of the dominant role and the score (0 to 100) of every role. */
export function RolesPanel({ playerId, squadId, roles, loading, error, onRetry }: Props) {
  const { t } = useTranslation()

  return (
    <Card title={t('details.roles')} hint={t('details.rolesHint')}>
      {loading && <Loading />}
      {error && <ErrorMessage message={error} onRetry={onRetry} />}
      {roles?.status === 'insufficient_data' && <div className="message">{t('roles.insufficient')}</div>}
      {roles?.status === 'ok' && (
        <>
          <div className="chips">
            <strong>{t('roles.dominant')}:</strong>
            {roles.dominant_role && <span className="chip chip-highlight">{t(`role.${roles.dominant_role.role}`)}</span>}
          </div>
          <div className="chips">
            <strong>{t('roles.secondary')}:</strong>
            {roles.secondary_roles.length === 0 && <span className="muted">{t('roles.none')}</span>}
            {roles.secondary_roles.map((item) => (
              <span className="chip" key={item.role}>
                {t(`role.${item.role}`)}
              </span>
            ))}
          </div>

          {roles.dominant_role && (
            <KeyAttributes
              playerId={playerId}
              squadId={squadId}
              position={roles.player.position_primary}
              role={roles.dominant_role.role}
            />
          )}

          {roles.roles.map((item, index) => (
            <div className={index === 0 ? 'role-row dominant' : 'role-row'} key={item.role}>
              <span className="role-name">{t(`role.${item.role}`)}</span>
              <div className="role-bar">
                <span style={{ width: `${item.score}%` }} />
              </div>
              <span className="role-score">{formatNumber(item.score)}</span>
            </div>
          ))}
        </>
      )}
    </Card>
  )
}
