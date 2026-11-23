import { useTranslation } from '../../hooks/useTranslation'

interface Props {
  message: string
  onRetry?: () => void
}

export function ErrorMessage({ message, onRetry }: Props) {
  const { t } = useTranslation()
  return (
    <div className="message message-error">
      <span>{message}</span>
      {onRetry && (
        <button className="btn" onClick={onRetry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  )
}
