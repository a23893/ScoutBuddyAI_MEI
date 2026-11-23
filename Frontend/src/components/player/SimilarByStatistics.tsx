import { getSimilarByStatistics } from '../../api/players'
import { SIMILAR_LIMIT } from '../../config/constants'
import { useApi } from '../../hooks/useApi'
import { useTranslation } from '../../hooks/useTranslation'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'
import { SimilarPlayersTable } from './SimilarPlayersTable'

/** Top 10 players with the closest statistics (k-nearest neighbors in the API). */
export function SimilarByStatistics({ playerId, squadId }: { playerId: string; squadId: string }) {
  const { t } = useTranslation()
  const { data, loading, error, reload } = useApi(
    () => getSimilarByStatistics(playerId, squadId, SIMILAR_LIMIT),
    [playerId, squadId],
  )

  return (
    <Card title={t('details.similarStats')} hint={t('details.similarStatsHint')}>
      {loading && <Loading />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {data && data.similar_players.length === 0 && <div className="message">{t('similar.empty')}</div>}
      {data && data.similar_players.length > 0 && <SimilarPlayersTable players={data.similar_players} />}
    </Card>
  )
}
