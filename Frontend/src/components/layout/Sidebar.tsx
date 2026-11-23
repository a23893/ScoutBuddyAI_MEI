import { ArrowLeftRight, MessageSquare, User, Users } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { useTranslation } from '../../hooks/useTranslation'

const ITEMS = [
  { to: '/players', label: 'nav.players', icon: Users },
  { to: '/player', label: 'nav.playerDetails', icon: User },
  { to: '/compare', label: 'nav.compare', icon: ArrowLeftRight },
  { to: '/chat', label: 'nav.chat', icon: MessageSquare },
]

export function Sidebar({ collapsed, onNavigate }: { collapsed: boolean; onNavigate: () => void }) {
  const { t } = useTranslation()

  return (
    <aside className={collapsed ? 'sidebar collapsed' : 'sidebar'}>
      <nav>
        {ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} className={({ isActive }) => (isActive ? 'sidebar-link active' : 'sidebar-link')} title={t(label)} onClick={onNavigate}>
            <Icon size={20} />
            <span className="sidebar-label">{t(label)}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
