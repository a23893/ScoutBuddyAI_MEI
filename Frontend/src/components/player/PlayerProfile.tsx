import { getPlayer, getRoles, getStatistics } from '../../api/players'
import { useApi } from '../../hooks/useApi'
import { useTranslation } from '../../hooks/useTranslation'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'
import { AttributeRadar } from './AttributeRadar'
import { DetailedStats } from './DetailedStats'
import { PlayerOverview } from './PlayerOverview'
import { RolesPanel } from './RolesPanel'
import { SimilarByRole } from './SimilarByRole'
import { SimilarByStatistics } from './SimilarByStatistics'
import { SummaryPanel } from './SummaryPanel'

interface Props {
  playerId: string
  squadId?: string
  /** Smaller version used by the compare page: no similar players and no AI summary. */
  compact?: boolean
  onSquadChange: (squadId: string) => void
}

/** Everything about one player. Each section loads its own data, so one failure does not hide the others. */
export function PlayerProfile({ playerId, squadId, compact = false, onSquadChange }: Props) {
  const { t } = useTranslation()
  const detail = useApi(() => getPlayer(playerId), [playerId])

  // A player who changed squad has one entry per squad. Use the chosen squad, or the one with most minutes.
  const squad = detail.data?.squads.find((item) => item.squad_id === squadId) ?? detail.data?.squads[0]
  const activeSquadId = squad?.squad_id

  const stats = useApi(activeSquadId ? () => getStatistics(playerId, activeSquadId) : null, [playerId, activeSquadId])
  const roles = useApi(activeSquadId ? () => getRoles(playerId, activeSquadId) : null, [playerId, activeSquadId])

  if (detail.loading) return <Loading />
  if (detail.error || !detail.data || !squad) {
    return <ErrorMessage message={detail.error ?? t('details.notFound')} onRetry={detail.reload} />
  }

  const statisticsCard = stats.data ? (
    <DetailedStats statistics={stats.data.statistics} />
  ) : (
    <Card title={t('details.detailed')}>
      {stats.loading && <Loading />}
      {stats.error && <ErrorMessage message={stats.error} onRetry={stats.reload} />}
    </Card>
  )
  const rolesPanel = (
    <RolesPanel playerId={playerId} squadId={squad.squad_id} roles={roles.data} loading={roles.loading} error={roles.error} onRetry={roles.reload} />
  )

  return (
    <div className={compact ? 'profile compact' : 'profile'}>
      <div className="profile-top">
        <PlayerOverview detail={detail.data} squad={squad} statistics={stats.data?.statistics ?? null} onSquadChange={onSquadChange} />
        <AttributeRadar
          playerId={playerId}
          squadId={squad.squad_id}
          positions={squad.position_secondary ? [squad.position_primary, squad.position_secondary] : [squad.position_primary]}
        />
      </div>

      {compact ? (
        <>
          {rolesPanel}
          {statisticsCard}
        </>
      ) : (
        <>
          {statisticsCard}
          <SimilarByStatistics playerId={playerId} squadId={squad.squad_id} />
          {rolesPanel}
          <SimilarByRole playerId={playerId} squadId={squad.squad_id} roles={roles.data} />
          <SummaryPanel playerId={playerId} squadId={squad.squad_id} />
        </>
      )}
    </div>
  )
}
