import { useTranslation } from '../../hooks/useTranslation'

export function Loading({ text }: { text?: string }) {
  const { t } = useTranslation()
  return (
    <div className="loading">
      <div className="spinner" />
      <span>{text ?? t('common.loading')}</span>
    </div>
  )
}
