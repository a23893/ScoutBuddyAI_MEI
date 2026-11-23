import { Info, Languages, Menu, Moon, Sun } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useSettings } from '../../context/SettingsContext'
import { useTranslation } from '../../hooks/useTranslation'
import { LANGUAGES, type Language } from '../../i18n'

export function Header({ onToggleSidebar }: { onToggleSidebar: () => void }) {
  const { theme, toggleTheme, language, setLanguage } = useSettings()
  const { t } = useTranslation()

  return (
    <header className="header">
      <div className="header-left">
        <button className="btn btn-icon" onClick={onToggleSidebar} title={t('header.toggleSidebar')} aria-label={t('header.toggleSidebar')}>
          <Menu size={20} />
        </button>
        <span className="brand">ScoutBuddy AI</span>
      </div>
      <div className="header-right">
        <Languages size={18} className="muted" />
        <select
          className="select"
          value={language}
          onChange={(event) => setLanguage(event.target.value as Language)}
          aria-label={t('header.language')}
          title={t('header.language')}
        >
          {LANGUAGES.map((item) => (
            <option key={item.code} value={item.code}>
              {item.label}
            </option>
          ))}
        </select>
        <Link className="btn btn-icon" to="/info" title={t('nav.info')} aria-label={t('nav.info')}>
          <Info size={20} />
        </Link>
        <button className="btn btn-icon" onClick={toggleTheme} title={t('header.toggleTheme')} aria-label={t('header.toggleTheme')}>
          {theme === 'light' ? <Moon size={20} /> : <Sun size={20} />}
        </button>
      </div>
    </header>
  )
}
