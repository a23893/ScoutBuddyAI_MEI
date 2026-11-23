import { User } from 'lucide-react'

/** The player photo. There are no photos yet, so it is only an icon. */
export function PlayerAvatar({ small = false }: { small?: boolean }) {
  return (
    <div className={small ? 'avatar small' : 'avatar'}>
      <User size={small ? 32 : 64} />
    </div>
  )
}
