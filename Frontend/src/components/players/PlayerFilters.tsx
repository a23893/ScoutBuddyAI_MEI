import type { PlayerFilters as Filters } from '../../api/players'
import { LEAGUES, POSITIONS } from '../../config/constants'
import { useTranslation } from '../../hooks/useTranslation'
import type { Position } from '../../types/api'

interface Props {
  value: Filters
  onChange: (filters: Filters) => void
}

const toNumber = (text: string): number | '' => (text === '' ? '' : Number(text))

export function PlayerFilters({ value, onChange }: Props) {
  const { t } = useTranslation()
  const set = (changes: Filters) => onChange({ ...value, ...changes })

  return (
    <div className="filters">
      <div className="field">
        <label>{t('filter.position')}</label>
        <select className="select" title={t('filter.positionHint')} value={value.position ?? ''} onChange={(e) => set({ position: e.target.value as Position | '' })}>
          <option value="">{t('common.all')}</option>
          {POSITIONS.map((position) => (
            <option key={position} value={position}>
              {t(`position.${position}`)}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>{t('filter.league')}</label>
        <select className="select" value={value.competition ?? ''} onChange={(e) => set({ competition: e.target.value })}>
          <option value="">{t('common.all')}</option>
          {LEAGUES.map((league) => (
            <option key={league} value={league}>
              {league}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>{t('filter.squad')}</label>
        <input className="input" value={value.squad ?? ''} placeholder={t('filter.squadPlaceholder')} onChange={(e) => set({ squad: e.target.value })} />
      </div>
      <div className="field">
        <label>{t('filter.nation')}</label>
        <input className="input" value={value.nation ?? ''} maxLength={3} placeholder={t('filter.nationPlaceholder')} onChange={(e) => set({ nation: e.target.value.toUpperCase() })} />
      </div>
      <div className="field">
        <label>{t('filter.minAge')}</label>
        <input className="input" type="number" min={15} max={45} value={value.min_age ?? ''} onChange={(e) => set({ min_age: toNumber(e.target.value) })} />
      </div>
      <div className="field">
        <label>{t('filter.maxAge')}</label>
        <input className="input" type="number" min={15} max={45} value={value.max_age ?? ''} onChange={(e) => set({ max_age: toNumber(e.target.value) })} />
      </div>
      <div className="field">
        <label>{t('filter.minMinutes')}</label>
        <input className="input" type="number" min={0} step={100} value={value.min_minutes ?? ''} onChange={(e) => set({ min_minutes: toNumber(e.target.value) })} />
      </div>
    </div>
  )
}
