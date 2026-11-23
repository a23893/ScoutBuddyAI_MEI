import { ArrowDown, ArrowUp, ArrowUpDown } from 'lucide-react'
import { GENERAL_STATS } from '../../config/attributes'
import { useTranslation } from '../../hooks/useTranslation'
import type { Position, PlayerListItem } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { PositionBadge } from '../common/PositionBadge'

export interface Sort {
  by: string
  dir: 'asc' | 'desc'
}

interface Column {
  key: string
  label: string
  /** Numbers are first sorted from the highest, text from A to Z. */
  numeric: boolean
}

const COLUMNS: Column[] = [
  { key: 'player_name', label: 'col.player', numeric: false },
  { key: 'squad_name', label: 'col.squad', numeric: false },
  { key: 'competition_name', label: 'col.league', numeric: false },
  { key: 'pos_primary', label: 'col.position', numeric: false },
  { key: 'pos_secondary', label: 'col.position2', numeric: false },
  { key: 'age', label: 'col.age', numeric: true },
  { key: 'nation_code', label: 'col.nation', numeric: false },
  { key: 'minutes', label: 'col.minutes', numeric: true },
]

const STAT_COLUMNS: Column[] = GENERAL_STATS.map(({ key, label }) => ({ key, label, numeric: true }))

interface Props {
  players: PlayerListItem[]
  sort: Sort
  onSort: (column: string, numeric: boolean) => void
  /** Also show the general statistics (goals, assists...) of each player. */
  detailed: boolean
  onSelect: (player: PlayerListItem) => void
}

// The raw position is the first position and, if there is one, the second (MFFW is MF and FW).
const secondPosition = (raw: string): Position | null => (raw.length > 2 ? (raw.slice(2) as Position) : null)

export function PlayersTable({ players, sort, onSort, detailed, onSelect }: Props) {
  const { t } = useTranslation()
  const columns = detailed ? [...COLUMNS, ...STAT_COLUMNS] : COLUMNS

  return (
    <div className="table-wrapper">
      <table className="table">
        <thead>
          <tr>
            {columns.map((column) => {
              const active = sort.by === column.key
              const Icon = !active ? ArrowUpDown : sort.dir === 'asc' ? ArrowUp : ArrowDown
              return (
                <th key={column.key} className={column.numeric ? 'number' : ''} aria-sort={active ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}>
                  <button className={active ? 'sort-button active' : 'sort-button'} onClick={() => onSort(column.key, column.numeric)}>
                    {t(column.label)} <Icon size={14} />
                  </button>
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {players.map((player) => (
            <tr key={`${player.player_id}-${player.squad_id}`} className="clickable" onClick={() => onSelect(player)}>
              <td>{player.player_name}</td>
              <td>{player.squad_name}</td>
              <td>{player.competition_name}</td>
              <td>
                <PositionBadge position={player.position_primary} raw={player.position} />
              </td>
              <td>
                <PositionBadge position={secondPosition(player.position)} raw={player.position} />
              </td>
              <td className="number">{player.age}</td>
              <td>{player.nation_code}</td>
              <td className="number">{player.minutes}</td>
              {detailed &&
                STAT_COLUMNS.map((column) => (
                  <td className="number" key={column.key}>
                    {player.statistics[column.key] === undefined ? '-' : formatNumber(player.statistics[column.key])}
                  </td>
                ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
