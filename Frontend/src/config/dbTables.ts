import { statDescriptions } from '../data/statDescriptions'

export interface DbColumn {
  name: string
  description: string
}

export interface DbTable {
  name: string
  description: string
  columns: DbColumn[]
}

// Columns of player_stats are every statistic of the dictionary, except these that live in other tables.
const NOT_STATISTICS = [
  'player_name', 'nation_code', 'pos_raw', 'squad_name', 'competition_name',
  'age', 'birth_year', 'matches_played', 'starts', 'minutes', 'nineties',
]

const statisticColumns: DbColumn[] = Object.entries(statDescriptions)
  .filter(([name]) => !NOT_STATISTICS.includes(name))
  .map(([name, description]) => ({ name, description }))

/** The tables of the MySQL database (see Data/colunas.md). Descriptions are in English, like the dataset. */
export const DB_TABLES: DbTable[] = [
  {
    name: 'competition',
    description: 'The 5 leagues.',
    columns: [
      { name: 'competition_id', description: 'UUID of the league (primary key)' },
      { name: 'competition_name', description: 'League name' },
    ],
  },
  {
    name: 'squad',
    description: 'The 98 squads. Each squad plays in one league.',
    columns: [
      { name: 'squad_id', description: 'UUID of the squad (primary key)' },
      { name: 'squad_name', description: 'Squad name' },
      { name: 'competition_id', description: 'League of the squad (competition.competition_id)' },
    ],
  },
  {
    name: 'player',
    description: 'The 2790 players.',
    columns: [
      { name: 'player_id', description: 'UUID of the player (primary key)' },
      { name: 'player_name', description: "Player's name" },
      { name: 'player_name_search', description: 'Name in lower case without accents, used to search' },
      { name: 'nation_code', description: "Three letter code of the player's nation" },
      { name: 'birth_year', description: 'Year of birth' },
    ],
  },
  {
    name: 'player_squad',
    description: 'A player at a squad: position, age and playing time. A player who changed squad has one row per squad.',
    columns: [
      { name: 'player_squad_id', description: 'UUID of the player at the squad (primary key)' },
      { name: 'player_id', description: 'The player (player.player_id)' },
      { name: 'squad_id', description: 'The squad (squad.squad_id)' },
      { name: 'pos_raw', description: 'Position as in the dataset, e.g. MFFW (first MF, then FW)' },
      { name: 'pos_primary', description: 'First position: GK, DF, MF or FW' },
      { name: 'pos_secondary', description: 'Second position, empty if the player has only one' },
      { name: 'age', description: "Player's age" },
      { name: 'matches_played', description: 'Matches played' },
      { name: 'starts', description: 'Matches started' },
      { name: 'minutes', description: 'Minutes played' },
      { name: 'nineties', description: 'Minutes played divided by 90' },
    ],
  },
  {
    name: 'player_stats',
    description: 'Statistics of each player_squad: per 90 minutes (_per90), percentages (_pct), and season totals for some.',
    columns: [{ name: 'player_squad_id', description: 'The player at the squad (player_squad.player_squad_id)' }, ...statisticColumns],
  },
]
