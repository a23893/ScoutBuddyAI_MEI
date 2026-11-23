import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Header } from './Header'
import { Sidebar } from './Sidebar'

const isSmallScreen = () => window.matchMedia('(max-width: 760px)').matches

/** Header on top, collapsible menu on the left and the page on the right. */
export function Layout() {
  // On small screens the menu starts closed, because it opens on top of the page.
  const [collapsed, setCollapsed] = useState(isSmallScreen)

  return (
    <div className="app">
      <Header onToggleSidebar={() => setCollapsed((value) => !value)} />
      <div className="app-body">
        <Sidebar collapsed={collapsed} onNavigate={() => isSmallScreen() && setCollapsed(true)} />
        {!collapsed && <div className="sidebar-backdrop" onClick={() => setCollapsed(true)} />}
        <main className="main">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
