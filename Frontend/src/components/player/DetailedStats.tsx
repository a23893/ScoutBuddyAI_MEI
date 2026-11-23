import { STAT_GROUPS, groupOfStatistic } from '../../config/statGroups'
import { statDescriptions } from '../../data/statDescriptions'
import { useTranslation } from '../../hooks/useTranslation'
import { formatNumber } from '../../utils/format'
import { Card } from '../common/Card'

/** Every statistic of the player, in groups that can be opened and closed. */
export function DetailedStats({ statistics }: { statistics: Record<string, number> }) {
  const { t } = useTranslation()

  const groups = STAT_GROUPS.map((group) => ({
    group,
    rows: Object.entries(statistics).filter(([name]) => groupOfStatistic(name) === group),
  })).filter(({ rows }) => rows.length > 0)

  return (
    <Card title={t('details.detailed')} hint={t('details.detailedHint')}>
      {groups.map(({ group, rows }, index) => (
        <details className="stat-group" key={group} open={index === 0}>
          <summary>
            {t(`group.${group}`)} <span className="muted">({rows.length})</span>
          </summary>
          <div className="table-wrapper">
            <table className="table">
              <tbody>
                {rows.map(([name, value]) => (
                  <tr key={name}>
                    <td>
                      {statDescriptions[name] ?? name}
                      <div className="stat-name">{name}</div>
                    </td>
                    <td className="number">{formatNumber(value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      ))}
    </Card>
  )
}
