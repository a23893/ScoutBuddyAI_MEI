interface Props {
  checked: boolean
  onChange: (checked: boolean) => void
  label: string
  title?: string
}

/** On/off switch with a label (a styled checkbox, so it works with the keyboard and screen readers). */
export function Switch({ checked, onChange, label, title }: Props) {
  return (
    <label className="switch" title={title}>
      <input type="checkbox" role="switch" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <span className="switch-track">
        <span className="switch-thumb" />
      </span>
      <span>{label}</span>
    </label>
  )
}
