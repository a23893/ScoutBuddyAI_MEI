import { useCallback } from 'react'
import { useSettings } from '../context/SettingsContext'
import { translate } from '../i18n'

/** `t('some.key')` returns the text in the language chosen by the user. */
export function useTranslation() {
  const { language } = useSettings()
  const t = useCallback(
    (key: string, values?: Record<string, string | number>) => translate(language, key, values),
    [language],
  )
  return { t, language }
}
