import { ArrowLeftRight } from 'lucide-react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Card } from '../components/common/Card'
import { PlayerProfile } from '../components/player/PlayerProfile'
import { PlayerSearchBar } from '../components/players/PlayerSearchBar'
import { useTranslation } from '../hooks/useTranslation'
import { playerLink } from '../utils/links'

export function PlayerDetailsPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { playerId } = useParams()
  const [searchParams, setSearchParams] = useSearchParams()
  const squadId = searchParams.get('squad_id') ?? undefined

  const searchBar = <PlayerSearchBar onSelect={(player) => navigate(playerLink(player.player_id, player.squad_id))} />

  // The menu item "Player Details" opens this page without a player: ask the user to choose one.
  if (!playerId) {
    return (
      <div className="page">
        <h1 className="page-title">{t('nav.playerDetails')}</h1>
        {searchBar}
        <Card title={t('details.emptyTitle')}>
          <p className="muted" style={{ margin: 0 }}>{t('details.emptyText')}</p>
        </Card>
      </div>
    )
  }

  const compareLink = `/compare?left=${playerId}${squadId ? `&leftSquad=${squadId}` : ''}`

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title">{t('nav.playerDetails')}</h1>
        <button className="btn btn-primary" onClick={() => navigate(compareLink)}>
          <ArrowLeftRight size={16} /> {t('details.compare')}
        </button>
      </div>
      {searchBar}
      <PlayerProfile playerId={playerId} squadId={squadId} onSquadChange={(id) => setSearchParams({ squad_id: id })} />
    </div>
  )
}
