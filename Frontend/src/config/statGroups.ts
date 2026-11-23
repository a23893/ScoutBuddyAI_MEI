export type StatGroup = 'shooting' | 'passing' | 'creation' | 'defending' | 'possession' | 'other'

export const STAT_GROUPS: StatGroup[] = ['shooting', 'passing', 'creation', 'defending', 'possession', 'other']

// The first rule that matches the statistic name decides its group.
const RULES: [StatGroup, RegExp][] = [
  ['shooting', /^(goals|shots|sot|g_per|sho_|pk_att|pk_won|pk_con)/],
  ['creation', /^(assists|sca|gca|pas_ass|ppa|crs_pa)/],
  ['passing', /^(pas_|tb|sw|ck|ti(_|$)|crs)/],
  ['defending', /^(tkl|press|pres_|blocks|blk_|interceptions|clr|err|aer_|recov)/],
  ['possession', /^(touches|tou_|dri_|carries|car_|cpa|rec)/],
]

export function groupOfStatistic(name: string): StatGroup {
  return RULES.find(([, pattern]) => pattern.test(name))?.[0] ?? 'other'
}
