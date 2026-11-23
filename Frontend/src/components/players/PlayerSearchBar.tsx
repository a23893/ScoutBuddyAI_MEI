import { Search } from 'lucide-react'
import { useState, type KeyboardEvent } from 'react'
import { searchPlayers } from '../../api/players'
import { useApi } from '../../hooks/useApi'
import { useDebounce } from '../../hooks/useDebounce'
import { useTranslation } from '../../hooks/useTranslation'
import type { PlayerEntry } from '../../types/api'
import { PositionBadge } from '../common/PositionBadge'

interface Props {
  onSelect: (player: PlayerEntry) => void
  /** Called when the user presses Enter without choosing a suggestion. */
  onSubmit?: (text: string) => void
  placeholder?: string
}

/** Search box that suggests players while the user types. */
export function PlayerSearchBar({ onSelect, onSubmit, placeholder }: Props) {
  const { t } = useTranslation()
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)

  const term = useDebounce(text.trim(), 300)
  const { data, loading } = useApi(term.length >= 2 ? () => searchPlayers({ search: term }, 1, 8) : null, [term])
  const suggestions = data?.items ?? []
  const showList = open && term.length >= 2 && !loading

  function choose(player: PlayerEntry) {
    setText(player.player_name)
    setOpen(false)
    setActive(-1)
    onSelect(player)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActive((index) => Math.min(index + 1, suggestions.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive((index) => Math.max(index - 1, 0))
    } else if (event.key === 'Enter') {
      if (active >= 0 && suggestions[active]) choose(suggestions[active])
      else {
        setOpen(false)
        onSubmit?.(text.trim())
      }
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="search">
      <div className="search-box">
        <Search size={18} />
        <input
          className="input"
          value={text}
          placeholder={placeholder ?? t('players.searchPlaceholder')}
          onChange={(event) => {
            setText(event.target.value)
            setOpen(true)
            setActive(-1)
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          onKeyDown={handleKeyDown}
        />
      </div>
      {showList && (
        <ul className="suggestions">
          {suggestions.length === 0 && <li className="suggestion-empty">{t('players.noSuggestions')}</li>}
          {suggestions.map((player, index) => (
            <li
              key={`${player.player_id}-${player.squad_id}`}
              className={index === active ? 'suggestion active' : 'suggestion'}
              onMouseDown={(event) => {
                event.preventDefault() // keeps the focus, so the list does not close before the click
                choose(player)
              }}
            >
              <span>{player.player_name}</span>
              <span className="muted">
                {player.squad_name} · {player.competition_name} <PositionBadge position={player.position_primary} raw={player.position} short />
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
