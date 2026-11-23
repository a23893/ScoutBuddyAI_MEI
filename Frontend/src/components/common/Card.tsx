import type { ReactNode } from 'react'

interface Props {
  title?: string
  hint?: string
  actions?: ReactNode
  className?: string
  children: ReactNode
}

/** A white box with an optional title, hint and buttons on the right. */
export function Card({ title, hint, actions, className = '', children }: Props) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && (
        <div className="card-header">
          <div>
            {title && <h2 className="card-title">{title}</h2>}
            {hint && <p className="card-hint">{hint}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  )
}
