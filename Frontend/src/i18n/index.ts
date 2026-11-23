import { en } from './en'
import { es } from './es'
import { pt } from './pt'

export type Language = 'en' | 'pt' | 'es'

export const LANGUAGES: { code: Language; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'pt', label: 'Português' },
  { code: 'es', label: 'Español' },
]

const dictionaries: Record<Language, Record<string, string>> = { en, pt, es }

/** Text of `key` in the language. {name} placeholders are replaced with the values. Falls back to English. */
export function translate(language: Language, key: string, values?: Record<string, string | number>): string {
  const text = dictionaries[language][key] ?? dictionaries.en[key] ?? key
  if (!values) return text
  return text.replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? `{${name}}`))
}
