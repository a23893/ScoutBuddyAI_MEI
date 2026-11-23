import type { Position } from '../types/api'

/**
 * Statistics shown in the Attribute Analysis Polygon of each position.
 * They are per 90 minutes (or percentages) and the chart shows the percentile compared with the same position.
 * To change them, edit this list and add a text `attr.<name>` in src/i18n/en.ts, pt.ts and es.ts.
 */
export const RADAR_ATTRIBUTES: Record<Position, string[]> = {
  GK: ['pas_tot_att_per90', 'pas_tot_cmp_pct', 'pas_lon_cmp_pct', 'pas_tot_dist_per90', 'clr_per90', 'aer_won_per90'],
  DF: [
    'tkl_won_per90', 'interceptions_per90', 'clr_per90', 'aer_won_per90',
    'pas_prog_per90', 'pas_tot_cmp_pct', 'car_prog_per90', 'blocks_per90',
  ],
  MF: [
    'pas_prog_per90', 'pas_3rd_per90', 'sca_per90', 'tkl_won_per90',
    'interceptions_per90', 'dri_succ_per90', 'car_prog_per90', 'shots_per90',
  ],
  FW: [
    'goals_per90', 'sot_per90', 'shots_per90', 'assists_per90',
    'sca_per90', 'dri_succ_per90', 'tou_att_pen_per90', 'pres_att_3rd_per90',
  ],
}

/** Statistics shown next to the photo, with the text key of each one. */
export const GENERAL_STATS = [
  { key: 'goals', label: 'stat.goals' },
  { key: 'assists', label: 'stat.assists' },
  { key: 'shots', label: 'stat.shots' },
  { key: 'sot', label: 'stat.shotsOnTarget' },
  { key: 'crd_y', label: 'stat.yellowCards' },
  { key: 'crd_r', label: 'stat.redCards' },
  { key: 'fls', label: 'stat.foulsCommitted' },
]
