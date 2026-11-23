import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { LANGUAGES, type Language } from '../i18n'

type Theme = 'light' | 'dark'

interface Settings {
  theme: Theme
  toggleTheme: () => void
  language: Language
  setLanguage: (language: Language) => void
}

const SettingsContext = createContext<Settings | null>(null)

function readTheme(): Theme {
  const saved = localStorage.getItem('theme')
  if (saved === 'light' || saved === 'dark') return saved
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

function readLanguage(): Language {
  const saved = localStorage.getItem('language')
  return LANGUAGES.some((language) => language.code === saved) ? (saved as Language) : 'en'
}

/** Theme (light or dark) and language of the app. Both are remembered in the browser. */
export function SettingsProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(readTheme)
  const [language, setLanguage] = useState<Language>(readLanguage)

  useEffect(() => {
    document.documentElement.dataset.theme = theme // the CSS colors change with this attribute
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('language', language)
  }, [language])

  const toggleTheme = () => setTheme((current) => (current === 'light' ? 'dark' : 'light'))

  return (
    <SettingsContext.Provider value={{ theme, toggleTheme, language, setLanguage }}>
      {children}
    </SettingsContext.Provider>
  )
}

export function useSettings(): Settings {
  const settings = useContext(SettingsContext)
  if (!settings) throw new Error('useSettings must be used inside SettingsProvider')
  return settings
}
