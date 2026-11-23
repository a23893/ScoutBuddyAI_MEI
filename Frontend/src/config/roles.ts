import type { Position } from '../types/api'

/**
 * The 3 key attributes of each role, by position. It mirrors player_roles.md and
 * Backend/app/ml/role_definitions.py: if the roles change there, change them here too.
 */
export const ROLES: Record<Position, Record<string, string[]>> = {
  GK: {
    'Ball Playing Keeper': ['pas_tot_att_per90', 'pas_tot_cmp_pct', 'pas_lon_cmp_pct'],
  },
  DF: {
    'Traditional Defender': ['interceptions_per90', 'clr_per90', 'blocks_per90'],
    'Offensive Defender': ['pas_3rd_per90', 'crs_pa_per90', 'assists_per90'],
    'Ball Playing Defender': ['pas_prog_per90', 'pas_lon_cmp_per90', 'pas_tot_cmp_pct'],
    'Ball Progressor': ['car_prog_per90', 'car_3rd_per90', 'rec_prog_per90'],
    'Aerial Stopper': ['aer_won_per90', 'aer_won_pct', 'clr_per90'],
  },
  MF: {
    Destroyer: ['tkl_won_per90', 'interceptions_per90', 'blocks_per90'],
    Playmaker: ['pas_3rd_per90', 'gca_per90', 'pas_ass_per90'],
    Dribbler: ['dri_succ_per90', 'sca_drib_per90', 'gca_drib_per90'],
    'Ball Progressor': ['car_prog_per90', 'car_3rd_per90', 'rec_prog_per90'],
    'Deep-Lying Playmaker': ['pas_tot_att_per90', 'pas_prog_per90', 'pas_tot_cmp_pct'],
    'Attacking Midfielder': ['sca_per90', 'shots_per90', 'tou_att_pen_per90'],
    'Box-to-Box': ['tkl_won_per90', 'car_prog_per90', 'pas_prog_per90'],
  },
  FW: {
    'Goal Scorer': ['goals_per90', 'sot_per90', 'tou_att_pen_per90'],
    Playmaker: ['pas_3rd_per90', 'gca_per90', 'pas_ass_per90'],
    Dribbler: ['dri_succ_per90', 'sca_drib_per90', 'gca_drib_per90'],
    'Target Man': ['aer_won_per90', 'tou_att_pen_per90', 'aer_won_pct'],
    'Pressing Forward': ['pres_att_3rd_per90', 'tkl_att_3rd_per90', 'press_per90'],
  },
}
