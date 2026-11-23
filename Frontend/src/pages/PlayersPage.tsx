import { X } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { searchPlayers, type PlayerFilters as Filters } from '../api/players'
import { Card } from '../components/common/Card'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Loading } from '../components/common/Loading'
import { Pagination } from '../components/common/Pagination'
import { PlayerFilters } from '../components/players/PlayerFilters'
import { PlayerSearchBar } from '../components/players/PlayerSearchBar'
import { Switch } from '../components/common/Switch'
import { PlayersTable, type Sort } from '../components/players/PlayersTable'
import { GENERAL_STATS } from '../config/attributes'
import { PAGE_SIZE } from '../config/constants'
import { useApi } from '../hooks/useApi'
import { useDebounce } from '../hooks/useDebounce'
import { useLocalStorage } from '../hooks/useLocalStorage'
import { useTranslation } from '../hooks/useTranslation'
import { playerLink } from '../utils/links'

export function PlayersPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [filters, setFilters] = useState<Filters>({})
  const [page, setPage] = useState(1)
  const [sort, setSort] = useState<Sort>({ by: 'player_name', dir: 'asc' })
  const [detailed, setDetailed] = useLocalStorage('players-detailed', false) // remembered in the browser

  const debouncedFilters = useDebounce(filters, 400) // wait until the user stops typing in the filters
  const { data, loading, error, reload } = useApi(
    () =>
      searchPlayers(debouncedFilters, page, PAGE_SIZE, {
        sortBy: sort.by,
        sortDir: sort.dir,
        statistics: detailed ? GENERAL_STATS.map((stat) => stat.key) : [],
      }),
    [debouncedFilters, page, sort, detailed],
  )

  // A click on a column sorts by it, another click on the same column reverses the order.
  function changeSort(column: string, numeric: boolean) {
    setSort((current) =>
      current.by === column
        ? { by: column, dir: current.dir === 'asc' ? 'desc' : 'asc' }
        : { by: column, dir: numeric ? 'desc' : 'asc' },
    )
    setPage(1)
  }

  function changeDetailed(value: boolean) {
    setDetailed(value)
    // The statistic columns disappear, so a sort by one of them would be invisible.
    if (!value && GENERAL_STATS.some((stat) => stat.key === sort.by)) setSort({ by: 'player_name', dir: 'asc' })
    setPage(1)
  }

  function changeFilters(next: Filters) {
    setFilters(next)
    setPage(1)
  }

  return (
    <div className="page">
      <h1 className="page-title">{t('players.title')}</h1>

      <PlayerSearchBar
        onSelect={(player) => navigate(playerLink(player.player_id, player.squad_id))}
        onSubmit={(text) => changeFilters({ ...filters, search: text })}
      />

      <Card
        title={t('players.filters')}
        actions={
          <button className="btn" onClick={() => changeFilters({})}>
            {t('players.clearFilters')}
          </button>
        }
      >
        {filters.search && (
          <div className="chips">
            <span className="chip">
              {filters.search}{' '}
              <button className="chip-remove" onClick={() => changeFilters({ ...filters, search: '' })}>
                <X size={12} />
              </button>
            </span>
          </div>
        )}
        <PlayerFilters value={filters} onChange={changeFilters} />
      </Card>

      <Card
        title={data ? t('players.found', { count: data.total }) : undefined}
        actions={<Switch checked={detailed} onChange={changeDetailed} label={t('players.detailed')} />}
      >
        {error && <ErrorMessage message={error} onRetry={reload} />}
        {loading && <Loading />}
        {!loading && data && data.items.length === 0 && <div className="message">{t('common.noResults')}</div>}
        {!loading && data && data.items.length > 0 && (
          <>
            <PlayersTable
              players={data.items}
              sort={sort}
              onSort={changeSort}
              detailed={detailed}
              onSelect={(player) => navigate(playerLink(player.player_id, player.squad_id))}
            />
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPageChange={setPage} />
          </>
        )}
      </Card>
    </div>
  )
}
