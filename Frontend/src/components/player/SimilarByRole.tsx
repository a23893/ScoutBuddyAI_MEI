import { useState } from 'react'
import { getSimilarByRole } from '../../api/players'
import { SIMILAR_LIMIT } from '../../config/constants'
import { useApi } from '../../hooks/useApi'
import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerRoles } from '../../types/api'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'
import { SimilarPlayersTable } from './SimilarPlayersTable'

interface Props {
  playerId: string
  squadId: string
  roles: PlayerRoles | null
}

/** Top 10 players closest to this player in a role. The role is the dominant one unless the user picks another. */
export function SimilarByRole({ playerId, squadId, roles }: Props) {
  const { t } = useTranslation()
  const [role, setRole] = useState('') // empty means the dominant role
  const canSearch = roles?.status === 'ok'

  const { data, loading, error, reload } = useApi(
    canSearch ? () => getSimilarByRole(playerId, squadId, role || undefined, SIMILAR_LIMIT) : null,
    [playerId, squadId, role, canSearch],
  )

  const selector = canSearch && (
    <div className="field">
      <label>{t('roles.chooseRole')}</label>
      <select className="select" value={role} onChange={(event) => setRole(event.target.value)}>
        <option value="">{t('roles.default')}</option>
        {roles.roles.map((item) => (
          <option key={item.role} value={item.role}>
            {t(`role.${item.role}`)}
          </option>
        ))}
      </select>
    </div>
  )

  return (
    <Card title={t('details.similarRoles')} hint={t('details.similarRolesHint')} actions={selector || undefined}>
      {roles?.status === 'insufficient_data' && <div className="message">{t('roles.insufficient')}</div>}
      {loading && <Loading />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {data && (
        <>
          <p className="muted" style={{ marginTop: 0 }}>
            {t('roles.chooseRole')}: <strong>{t(`role.${data.role}`)}</strong> ({t('roles.scoreOf')}: {data.reference_role_score})
          </p>
          {data.similar_players.length === 0 && <div className="message">{t('similar.empty')}</div>}
          {data.similar_players.length > 0 && <SimilarPlayersTable players={data.similar_players} />}
        </>
      )}
    </Card>
  )
}
