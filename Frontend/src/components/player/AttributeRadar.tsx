import { useState } from 'react'
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts'
import { getPercentiles } from '../../api/players'
import { RADAR_ATTRIBUTES } from '../../config/attributes'
import { useApi } from '../../hooks/useApi'
import { useTranslation } from '../../hooks/useTranslation'
import type { Position } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { Card } from '../common/Card'
import { ErrorMessage } from '../common/ErrorMessage'
import { Loading } from '../common/Loading'

interface Props {
  playerId: string
  squadId: string
  /** Positions of the player: the primary one first, then the secondary one if there is one. */
  positions: Position[]
}

interface Point {
  attribute: string
  percentile: number
  value: number
}

// The API describes the group as "MF players with at least 600 minutes", only the number is used here.
const minutesOf = (group: string) => group.match(/(\d+) minutes/)?.[1] ?? '600'

/** Splits a label in short lines, so that it fits next to the chart. */
function wrapLabel(text: string, maxLength = 14): string[] {
  const lines: string[] = []
  let line = ''
  for (const word of text.split(' ')) {
    if (line && `${line} ${word}`.length > maxLength) {
      lines.push(line)
      line = word
    } else {
      line = line ? `${line} ${word}` : word
    }
  }
  if (line) lines.push(line)
  return lines
}

interface TickProps {
  x?: number
  y?: number
  textAnchor?: 'start' | 'middle' | 'end' | 'inherit'
  payload?: { value: string }
}

function AttributeTick({ x = 0, y = 0, textAnchor, payload }: TickProps) {
  const lines = wrapLabel(payload?.value ?? '')
  return (
    <text x={x} y={y} textAnchor={textAnchor} fill="var(--text)" fontSize={11}>
      {lines.map((line, index) => (
        <tspan key={index} x={x} dy={index === 0 ? `${0.35 - (lines.length - 1) * 0.55}em` : '1.1em'}>
          {line}
        </tspan>
      ))}
    </text>
  )
}

/** Attribute Analysis Polygon: the most important statistics of a position, as percentiles from 0 to 100. */
export function AttributeRadar({ playerId, squadId, positions }: Props) {
  const { t } = useTranslation()
  const [chosen, setChosen] = useState<Position>(positions[0])
  const position = positions.includes(chosen) ? chosen : positions[0] // the player or squad may have changed
  const attributes = RADAR_ATTRIBUTES[position]

  const { data, loading, error, reload } = useApi(
    () => getPercentiles(playerId, squadId, attributes, position),
    [playerId, squadId, position],
  )

  // While the answer of a new position loads, `data` can still belong to the previous position.
  const ready = data !== null && !loading && attributes.every((name) => data.percentiles[name] !== undefined)

  const points: Point[] = ready
    ? attributes.map((name) => ({
        attribute: t(`attr.${name}`),
        percentile: data!.percentiles[name].percentile,
        value: data!.percentiles[name].value,
      }))
    : []

  // Only players with two positions can switch between the polygon of each one.
  const positionTabs = positions.length > 1 && (
    <div className="segmented">
      {positions.map((item) => (
        <button key={item} className={item === position ? 'active' : ''} onClick={() => setChosen(item)}>
          {t(`position.${item}`)}
        </button>
      ))}
    </div>
  )

  return (
    <Card
      title={t('details.attributes')}
      hint={data ? t('details.attributesHint', { minutes: minutesOf(data.reference_group) }) : undefined}
      actions={positionTabs || undefined}
    >
      {loading && <Loading />}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      {ready && (
        <ResponsiveContainer width="100%" height={340}>
          <RadarChart data={points} outerRadius="68%" margin={{ top: 24, right: 48, bottom: 24, left: 48 }}>
            <PolarGrid stroke="var(--border)" />
            <PolarAngleAxis dataKey="attribute" tick={<AttributeTick />} />
            <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} axisLine={false} />
            <Radar dataKey="percentile" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.3} strokeWidth={2}
              dot={{ r: 3, fill: 'var(--primary)', fillOpacity: 1 }} />
            <Tooltip
              formatter={(percentile, _name, item) => [
                `${formatNumber(Number(percentile))}  (${formatNumber((item.payload as Point).value)})`,
                (item.payload as Point).attribute,
              ]}
              contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 8 }}
            />
          </RadarChart>
        </ResponsiveContainer>
      )}
    </Card>
  )
}
