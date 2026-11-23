/** Page of a player. squad_id chooses the squad when the player played for more than one. */
export function playerLink(playerId: string, squadId?: string): string {
  return squadId ? `/player/${playerId}?squad_id=${squadId}` : `/player/${playerId}`
}
