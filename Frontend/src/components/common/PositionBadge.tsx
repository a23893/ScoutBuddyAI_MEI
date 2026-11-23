import { useTranslation } from '../../hooks/useTranslation'
import type { Position } from '../../types/api'

interface Props {
  /** null shows a grey "N/A" tag, for a player who has no second position. */
  position: Position | null
  /** Position as written in the dataset (e.g. MFFW), shown as a tooltip. */
  raw?: string
  /** Show GK, DF, MF or FW instead of the full name, for crowded tables. */
  short?: boolean
}

/** Colored round tag of a position: goalkeepers orange, defenders yellow, midfielders green, forwards blue. */
export function PositionBadge({ position, raw, short = false }: Props) {
  const { t } = useTranslation()
  if (position === null) {
    return <span className="chip pos-none" title={t('common.notApplicable')}>N/A</span>
  }
  return (
    <span className={`chip pos-${position}`} title={raw ?? position}>
      {short ? position : t(`position.${position}`)}
    </span>
  )
}
