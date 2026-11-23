import { useState } from 'react'
import { Card } from '../components/common/Card'
import { PositionBadge } from '../components/common/PositionBadge'
import { POSITIONS } from '../config/constants'
import { DB_TABLES } from '../config/dbTables'
import { ROLES } from '../config/roles'
import { useTranslation } from '../hooks/useTranslation'

/** Explains the player roles and lists the tables and columns of the database. */
export function InfoPage() {
  const { t } = useTranslation()
  const [filter, setFilter] = useState('')
  const search = filter.trim().toLowerCase()

  return (
    <div className="page">
      <h1 className="page-title">{t('info.title')}</h1>

      <Card title={t('info.rolesTitle')} hint={t('info.rolesText')}>
        {POSITIONS.map((position) => (
          <div className="info-block" key={position}>
            <h3>
              <PositionBadge position={position} />
            </h3>
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>{t('info.roleColumn')}</th>
                    <th>{t('info.attributesColumn')}</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(ROLES[position]).map(([role, attributes]) => (
                    <tr key={role}>
                      <td><strong>{t(`role.${role}`)}</strong></td>
                      <td className="wrap-cell">
                        {attributes.map((name) => (
                          <span className="chip" key={name} title={name}>{t(`attr.${name}`)}</span>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
      </Card>

      <Card
        title={t('info.dbTitle')}
        hint={t('info.dbText')}
        actions={<input className="input" value={filter} placeholder={t('info.searchColumns')} onChange={(event) => setFilter(event.target.value)} />}
      >
        {DB_TABLES.map((table) => {
          const columns = table.columns.filter(
            (column) => !search || column.name.toLowerCase().includes(search) || column.description.toLowerCase().includes(search),
          )
          if (columns.length === 0) return null
          return (
            <details className="stat-group" key={table.name} open={table.name !== 'player_stats' || search !== ''}>
              <summary>
                <code>{table.name}</code> <span className="muted">({columns.length} {t('info.columns')})</span>
              </summary>
              <p className="card-hint">{table.description}</p>
              <div className="table-wrapper">
                <table className="table">
                  <thead>
                    <tr>
                      <th>{t('info.column')}</th>
                      <th>{t('info.description')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {columns.map((column) => (
                      <tr key={column.name}>
                        <td><code>{column.name}</code></td>
                        <td className="wrap-cell">{column.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          )
        })}
      </Card>
    </div>
  )
}
