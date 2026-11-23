/** 12 stays 12, 0.4567 becomes 0.46. */
export function formatNumber(value: number): string {
  if (Number.isInteger(value)) return String(value)
  return String(Math.round(value * 100) / 100)
}
