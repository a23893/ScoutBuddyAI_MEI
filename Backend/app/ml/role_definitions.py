"""Player roles and the statistics that define them. Mirrors player_roles.md.

Roles are grouped by primary position (GK, DF, MF, FW). Each role has statistics
(columns of the player_stats table) with a weight, and the weights of a role add up to 1.
All statistics are "higher is better". To change a weight, edit the number here.
"""


def equal_weights(*statistics: str) -> dict[str, float]:
    return {statistic: 1 / len(statistics) for statistic in statistics}


ROLE_DEFINITIONS: dict[str, dict[str, dict[str, float]]] = {
    "GK": {
        "Ball Playing Keeper": equal_weights("pas_tot_att_per90", "pas_tot_cmp_pct", "pas_lon_cmp_pct"),
    },
    "DF": {
        "Traditional Defender": equal_weights("interceptions_per90", "clr_per90", "blocks_per90"),
        "Offensive Defender": equal_weights("pas_3rd_per90", "crs_pa_per90", "assists_per90"),
        "Ball Playing Defender": equal_weights("pas_prog_per90", "pas_lon_cmp_per90", "pas_tot_cmp_pct"),
        "Ball Progressor": equal_weights("car_prog_per90", "car_3rd_per90", "rec_prog_per90"),
        "Aerial Stopper": equal_weights("aer_won_per90", "aer_won_pct", "clr_per90"),
    },
    "MF": {
        "Destroyer": equal_weights("tkl_won_per90", "interceptions_per90", "blocks_per90"),
        "Playmaker": equal_weights("pas_3rd_per90", "gca_per90", "pas_ass_per90"),
        "Dribbler": equal_weights("dri_succ_per90", "sca_drib_per90", "gca_drib_per90"),
        "Ball Progressor": equal_weights("car_prog_per90", "car_3rd_per90", "rec_prog_per90"),
        "Deep-Lying Playmaker": equal_weights("pas_tot_att_per90", "pas_prog_per90", "pas_tot_cmp_pct"),
        "Attacking Midfielder": equal_weights("sca_per90", "shots_per90", "tou_att_pen_per90"),
        "Box-to-Box": equal_weights("tkl_won_per90", "car_prog_per90", "pas_prog_per90"),
    },
    "FW": {
        "Goal Scorer": equal_weights("goals_per90", "sot_per90", "tou_att_pen_per90"),
        "Playmaker": equal_weights("pas_3rd_per90", "gca_per90", "pas_ass_per90"),
        "Dribbler": equal_weights("dri_succ_per90", "sca_drib_per90", "gca_drib_per90"),
        "Target Man": equal_weights("aer_won_per90", "tou_att_pen_per90", "aer_won_pct"),
        "Pressing Forward": equal_weights("pres_att_3rd_per90", "tkl_att_3rd_per90", "press_per90"),
    },
}
