"""Build the final databases from the cleaned 2021-2022 CSV.

Outputs:
  bd_full/  normalized tables as CSV files linked by UUIDs (for the frontend):
            competition, squad, player, player_squad, player_stats
            (player_stats has a per 90 column for every count and a season total for a few)
  bd_ml/    one flat CSV with only the per 90 values and rates for similarity
            training, keeping only players with at least --min-minutes minutes
  Data/colunas.md  column dictionary for the new column names

All ids are UUIDv5 derived from natural keys, so the same id is generated for
the same entity in every table and in both folders, and re-running the script
always produces identical ids.

Usage:
    python scripts/clean_data.py
    python scripts/build_database.py [--min-minutes 450]
"""

import argparse
import csv
import math
import sys
import unicodedata
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "Data"

UUID_NAMESPACE = uuid.UUID("6f1c2b0e-5a0e-4d0a-9d54-3c7f5e8b1a42")
DEFAULT_MIN_MINUTES = 450

# Raw column -> database column. Rk is dropped, the 4 duplicated columns are
# dropped (see DUPLICATE_COLUMNS) and Goals is split into goals + goals_per90.
COLUMN_NAMES = {
    "Rk": None,
    "Player": "player_name",
    "Nation": "nation_code",
    "Pos": "pos_raw",
    "Squad": "squad_name",
    "Comp": "competition_name",
    "Age": "age",
    "Born": "birth_year",
    "MP": "matches_played",
    "Starts": "starts",
    "Min": "minutes",
    "90s": "nineties",
    "Goals": "goals",
    "Shots": "shots",
    "SoT": "sot",
    "SoT%": "sot_pct",
    "G/Sh": "g_per_sh",
    "G/SoT": "g_per_sot",
    "ShoDist": "sho_dist",
    "ShoFK": "sho_fk",
    "ShoPK": "sho_pk",
    "PKatt": "pk_att",
    "PasTotCmp": "pas_tot_cmp",
    "PasTotAtt": "pas_tot_att",
    "PasTotCmp%": "pas_tot_cmp_pct",
    "PasTotDist": "pas_tot_dist",
    "PasTotPrgDist": "pas_tot_prg_dist",
    "PasShoCmp": "pas_sho_cmp",
    "PasShoAtt": "pas_sho_att",
    "PasShoCmp%": "pas_sho_cmp_pct",
    "PasMedCmp": "pas_med_cmp",
    "PasMedAtt": "pas_med_att",
    "PasMedCmp%": "pas_med_cmp_pct",
    "PasLonCmp": "pas_lon_cmp",
    "PasLonAtt": "pas_lon_att",
    "PasLonCmp%": "pas_lon_cmp_pct",
    "Assists": "assists",
    "PasAss": "pas_ass",
    "Pas3rd": "pas_3rd",
    "PPA": "ppa",
    "CrsPA": "crs_pa",
    "PasProg": "pas_prog",
    "PasAtt": "pas_att",
    "PasLive": "pas_live",
    "PasDead": "pas_dead",
    "PasFK": "pas_fk",
    "TB": "tb",
    "PasPress": "pas_press",
    "Sw": "sw",
    "PasCrs": "pas_crs",
    "CK": "ck",
    "CkIn": "ck_in",
    "CkOut": "ck_out",
    "CkStr": "ck_str",
    "PasGround": "pas_ground",
    "PasLow": "pas_low",
    "PasHigh": "pas_high",
    "PaswLeft": "pasw_left",
    "PaswRight": "pasw_right",
    "PaswHead": "pasw_head",
    "TI": "ti",
    "PaswOther": "pasw_other",
    "PasCmp": "pas_cmp",
    "PasOff": "pas_off",
    "PasOut": "pas_out",
    "PasInt": "pas_int",
    "PasBlocks": "pas_blocks",
    "SCA": "sca",
    "ScaPassLive": "sca_pass_live",
    "ScaPassDead": "sca_pass_dead",
    "ScaDrib": "sca_drib",
    "ScaSh": "sca_sh",
    "ScaFld": "sca_fld",
    "ScaDef": "sca_def",
    "GCA": "gca",
    "GcaPassLive": "gca_pass_live",
    "GcaPassDead": "gca_pass_dead",
    "GcaDrib": "gca_drib",
    "GcaSh": "gca_sh",
    "GcaFld": "gca_fld",
    "GcaDef": "gca_def",
    "Tkl": "tkl",
    "TklWon": "tkl_won",
    "TklDef3rd": "tkl_def_3rd",
    "TklMid3rd": "tkl_mid_3rd",
    "TklAtt3rd": "tkl_att_3rd",
    "TklDri": "tkl_dri",
    "TklDriAtt": "tkl_dri_att",
    "TklDri%": "tkl_dri_pct",
    "TklDriPast": "tkl_dri_past",
    "Press": "press",
    "PresSucc": "pres_succ",
    "Press%": "press_pct",
    "PresDef3rd": "pres_def_3rd",
    "PresMid3rd": "pres_mid_3rd",
    "PresAtt3rd": "pres_att_3rd",
    "Blocks": "blocks",
    "BlkSh": "blk_sh",
    "BlkShSv": "blk_sh_sv",
    "BlkPass": "blk_pass",
    "Int": "interceptions",
    "Tkl+Int": "tkl_int",
    "Clr": "clr",
    "Err": "err",
    "Touches": "touches",
    "TouDefPen": "tou_def_pen",
    "TouDef3rd": "tou_def_3rd",
    "TouMid3rd": "tou_mid_3rd",
    "TouAtt3rd": "tou_att_3rd",
    "TouAttPen": "tou_att_pen",
    "TouLive": "tou_live",
    "DriSucc": "dri_succ",
    "DriAtt": "dri_att",
    "DriSucc%": "dri_succ_pct",
    "DriPast": "dri_past",
    "DriMegs": "dri_megs",
    "Carries": "carries",
    "CarTotDist": "car_tot_dist",
    "CarPrgDist": "car_prg_dist",
    "CarProg": "car_prog",
    "Car3rd": "car_3rd",
    "CPA": "cpa",
    "CarMis": "car_mis",
    "CarDis": "car_dis",
    "RecTarg": "rec_targ",
    "Rec": "rec",
    "Rec%": "rec_pct",
    "RecProg": "rec_prog",
    "CrdY": "crd_y",
    "CrdR": "crd_r",
    "2CrdY": "crd_y2",
    "Fls": "fls",
    "Fld": "fld",
    "Off": "off",
    "Crs": "crs",
    "TklW": "tkl_w",
    "PKwon": "pk_won",
    "PKcon": "pk_con",
    "OG": "og",
    "Recov": "recov",
    "AerWon": "aer_won",
    "AerLost": "aer_lost",
    "AerWon%": "aer_won_pct",
}

# These columns hold exactly the same values as the column they map to.
DUPLICATE_COLUMNS = {"PasAtt": "PasTotAtt", "PasCmp": "PasTotCmp", "PasCrs": "Crs", "TklW": "TklWon"}
PLAYER_COLUMNS = ["Player", "Nation", "Born"]
PLAYER_SQUAD_COLUMNS = ["Pos", "Age", "MP", "Starts", "Min", "90s"]
IDENTITY_COLUMNS = ["Rk", "Squad", "Comp"] + PLAYER_COLUMNS + PLAYER_SQUAD_COLUMNS

# Raw statistic columns in source order (Goals is expanded in stat_columns()).
STAT_RAW_COLUMNS = [c for c in COLUMN_NAMES if c not in IDENTITY_COLUMNS and c not in DUPLICATE_COLUMNS]

ML_CONTEXT_COLUMNS = ["player_squad_id", "player_id", "player_name", "squad_name", "competition_name",
                      "pos_primary", "pos_secondary", "age", "minutes", "nineties"]

ADDED_COLUMN_DESCRIPTIONS = {
    "competition_id": "UUID of the competition (league)",
    "squad_id": "UUID of the squad",
    "player_id": "UUID of the player (same player = same id, even across squads)",
    "player_squad_id": "UUID of the player + squad row (a player who changed squad has one row per squad)",
    "player_name_search": "Player's name in lower case without accents, for searching",
    "pos_primary": "First position in Pos (GK, DF, MF or FW)",
    "pos_secondary": "Second position in Pos, empty when the player has only one",
}

REMOVED_COLUMN_REASONS = {
    "Rk": "row rank of the source file, not a player attribute",
    **{raw: f"identical to `{COLUMN_NAMES[original]}`" for raw, original in DUPLICATE_COLUMNS.items()},
}

STATS_NOTE = (
    "The source file already gives every statistic per 90 minutes, kept in the `*_per90` columns. "
    "For a few headline events (goals, assists, shots, shots on target, penalties, own goals, cards, fouls, "
    "offsides and errors) a season total (column without suffix) is also provided, derived as "
    "`per90 x nineties` and rounded to a whole number, which is exact for these rare events. "
    "Percentages, ratios and averages "
    "(`*_pct`, `g_per_sh`, `g_per_sot`, `sho_dist`) have a single column. `matches_played`, `starts`, "
    "`minutes` and `nineties` are season totals."
)


# Percentages, ratios and averages are neither totals nor per 90 values: one column each.
RATE_RAW_COLUMNS = {c for c in STAT_RAW_COLUMNS if c.endswith("%") or c in ("G/Sh", "G/SoT", "ShoDist")}


# Counts that are worth showing as a season total next to the per 90 value (all exact, see STATS_NOTE).
TOTAL_RAW_COLUMNS = {
    "Goals", "Assists", "Shots", "SoT", "ShoPK", "PKatt", "PKwon", "PKcon", "OG",
    "CrdY", "CrdR", "2CrdY", "Fls", "Fld", "Off", "Err",
}


def per90_name(raw):
    return COLUMN_NAMES[raw] + "_per90"


def stat_columns():
    """player_stats columns: a per 90 column for every count, a total only for TOTAL_RAW_COLUMNS."""
    columns = []
    for raw in STAT_RAW_COLUMNS:
        if raw in RATE_RAW_COLUMNS:
            columns.append(COLUMN_NAMES[raw])
            continue
        if raw in TOTAL_RAW_COLUMNS:
            columns.append(COLUMN_NAMES[raw])
        columns.append(per90_name(raw))
    return columns


def ml_feature_columns():
    """Only per 90 values and rates, season totals depend on minutes played."""
    return [COLUMN_NAMES[raw] if raw in RATE_RAW_COLUMNS else per90_name(raw) for raw in STAT_RAW_COLUMNS]


def load_cleaned(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(COLUMN_NAMES):
            sys.exit("The cleaned CSV columns do not match COLUMN_NAMES, update the mapping.")
        return list(reader)


def check_duplicate_columns(rows):
    for duplicate, original in DUPLICATE_COLUMNS.items():
        differing = sum(row[duplicate] != row[original] for row in rows)
        if differing:
            sys.exit(f"{duplicate} is not identical to {original} in {differing} rows, cannot drop it.")


def season_total(per90, nineties):
    """The source divides by the rounded 90s column, so multiply by it to get the total back."""
    return math.floor(float(per90) * float(nineties) + 0.5)


_SPECIAL_LETTERS = str.maketrans({
    "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th",
    "ø": "o", "Ø": "O", "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ı": "i",
})


def search_key(name):
    """Lower case, no accents, no punctuation. Queries must be normalized the same way."""
    text = unicodedata.normalize("NFKD", name.translate(_SPECIAL_LETTERS))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = text.replace("-", " ").replace("\u2019", "").replace("'", "").replace(".", "")
    return " ".join(text.split())


def make_id(kind, *parts):
    return str(uuid.uuid5(UUID_NAMESPACE, "|".join((kind, *parts))))


def split_position(pos):
    return pos[:2], pos[2:]


def build_tables(rows):
    competition_ids = {name: make_id("competition", name) for name in sorted({r["Comp"] for r in rows})}

    squad_competitions = {}
    for row in rows:
        squad_competitions.setdefault(row["Squad"], set()).add(row["Comp"])
    multi = {s: c for s, c in squad_competitions.items() if len(c) > 1}
    if multi:
        sys.exit(f"Squads in more than one competition: {multi}")
    squad_ids = {name: make_id("squad", name) for name in sorted(squad_competitions)}

    nations = {}
    for row in rows:
        nations.setdefault((row["Player"], row["Born"]), set()).add(row["Nation"])
    conflicting = {k: v for k, v in nations.items() if len(v) > 1}
    if conflicting:
        sys.exit(f"Players with different nations across rows: {conflicting}")
    player_ids = {key: make_id("player", *key) for key in sorted(nations)}

    tables = {
        "competition": [{"competition_id": cid, "competition_name": name}
                        for name, cid in competition_ids.items()],
        "squad": [{"squad_id": squad_ids[name], "squad_name": name,
                   "competition_id": competition_ids[next(iter(squad_competitions[name]))]}
                  for name in squad_ids],
        "player": [{"player_id": pid, "player_name": name, "player_name_search": search_key(name),
                    "nation_code": next(iter(nations[(name, born)])), "birth_year": born}
                   for (name, born), pid in player_ids.items()],
        "player_squad": [],
        "player_stats": [],
    }

    for row in rows:
        player_id = player_ids[(row["Player"], row["Born"])]
        player_squad_id = make_id("player_squad", row["Player"], row["Born"], row["Squad"])
        primary, secondary = split_position(row["Pos"])
        tables["player_squad"].append({
            "player_squad_id": player_squad_id, "player_id": player_id, "squad_id": squad_ids[row["Squad"]],
            "pos_raw": row["Pos"], "pos_primary": primary, "pos_secondary": secondary, "age": row["Age"],
            "matches_played": row["MP"], "starts": row["Starts"], "minutes": row["Min"], "nineties": row["90s"],
        })

        stat_row = {"player_squad_id": player_squad_id}
        for raw in STAT_RAW_COLUMNS:
            name = COLUMN_NAMES[raw]
            if raw in RATE_RAW_COLUMNS:
                stat_row[name] = row[raw]
            else:
                if raw in TOTAL_RAW_COLUMNS:
                    stat_row[name] = season_total(row[raw], row["90s"])
                stat_row[per90_name(raw)] = row[raw]
        tables["player_stats"].append(stat_row)

    return tables


def build_ml_rows(tables, min_minutes):
    players = {p["player_id"]: p for p in tables["player"]}
    squads = {s["squad_id"]: s for s in tables["squad"]}
    competitions = {c["competition_id"]: c for c in tables["competition"]}
    stats = {s["player_squad_id"]: s for s in tables["player_stats"]}

    rows = []
    for ps in tables["player_squad"]:
        if float(ps["minutes"]) < min_minutes:
            continue
        squad = squads[ps["squad_id"]]
        row = {
            "player_squad_id": ps["player_squad_id"], "player_id": ps["player_id"],
            "player_name": players[ps["player_id"]]["player_name"], "squad_name": squad["squad_name"],
            "competition_name": competitions[squad["competition_id"]]["competition_name"],
            "pos_primary": ps["pos_primary"], "pos_secondary": ps["pos_secondary"],
            "age": ps["age"], "minutes": ps["minutes"], "nineties": ps["nineties"],
        }
        row.update({name: stats[ps["player_squad_id"]][name] for name in ml_feature_columns()})
        rows.append(row)
    return rows


def validate(tables, ml_rows):
    errors = []
    for name, key in (("competition", "competition_id"), ("squad", "squad_id"), ("player", "player_id"),
                      ("player_squad", "player_squad_id"), ("player_stats", "player_squad_id")):
        ids = [r[key] for r in tables[name]]
        if len(ids) != len(set(ids)):
            errors.append(f"{name}.{key} is not unique")

    competition_ids = {r["competition_id"] for r in tables["competition"]}
    squad_ids = {r["squad_id"] for r in tables["squad"]}
    player_ids = {r["player_id"] for r in tables["player"]}
    player_squad_ids = {r["player_squad_id"] for r in tables["player_squad"]}

    if any(r["competition_id"] not in competition_ids for r in tables["squad"]):
        errors.append("squad.competition_id points to a missing competition")
    if any(r["player_id"] not in player_ids or r["squad_id"] not in squad_ids for r in tables["player_squad"]):
        errors.append("player_squad has a foreign key to a missing player or squad")
    if {r["player_squad_id"] for r in tables["player_stats"]} != player_squad_ids:
        errors.append("player_stats and player_squad do not cover the same player_squad_ids")
    if any(r["player_squad_id"] not in player_squad_ids or r["player_id"] not in player_ids for r in ml_rows):
        errors.append("bd_ml has ids that do not exist in bd_full")
    return errors


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load_descriptions(path):
    """Read "name : description" lines of the 2021-2022 section of colunas.txt."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252")
    descriptions = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("2022"):
            break
        if " : " in line:
            name, description = line.split(" : ", 1)
            descriptions[name] = description
    return descriptions


def write_columns_doc(path, descriptions):
    lines = ["# 2021-2022", ""]
    for raw, new in COLUMN_NAMES.items():
        if new is None or raw in DUPLICATE_COLUMNS:
            continue
        if raw not in descriptions:
            sys.exit(f"No description for {raw} in colunas.txt")
        if raw in STAT_RAW_COLUMNS and raw not in RATE_RAW_COLUMNS:
            if raw in TOTAL_RAW_COLUMNS:
                lines.append(f"- `{new}` : {descriptions[raw]} (season total)")
            lines.append(f"- `{per90_name(raw)}` : {descriptions[raw]} (per 90 minutes)")
        else:
            lines.append(f"- `{new}` : {descriptions[raw]}")
    lines += ["", "## Removed columns", ""]
    lines += [f"- `{raw}` : {descriptions[raw]} (removed: {reason})" for raw, reason in REMOVED_COLUMN_REASONS.items()]
    lines += ["", "## Added columns", ""]
    lines += [f"- `{name}` : {text}" for name, text in ADDED_COLUMN_DESCRIPTIONS.items()]
    lines += ["", "## Notes", "", STATS_NOTE, ""]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--input", type=Path, default=DATA_DIR / "cleaned" / "player_stats_2021_2022_clean.csv")
    parser.add_argument("--columns-txt", type=Path, default=DATA_DIR / "colunas.txt")
    parser.add_argument("--min-minutes", type=float, default=DEFAULT_MIN_MINUTES,
                        help="minimum minutes played to be included in bd_ml (default: %(default)s)")
    parser.add_argument("--out-full", type=Path, default=ROOT / "bd_full")
    parser.add_argument("--out-ml", type=Path, default=ROOT / "bd_ml")
    parser.add_argument("--columns-doc", type=Path, default=DATA_DIR / "colunas.md")
    args = parser.parse_args()

    rows = load_cleaned(args.input)
    check_duplicate_columns(rows)
    tables = build_tables(rows)
    ml_rows = build_ml_rows(tables, args.min_minutes)

    errors = validate(tables, ml_rows)
    if errors:
        sys.exit("Validation failed, nothing written:\n" + "\n".join(errors))

    stats = stat_columns()
    columns = {
        "competition": ["competition_id", "competition_name"],
        "squad": ["squad_id", "squad_name", "competition_id"],
        "player": ["player_id", "player_name", "player_name_search", "nation_code", "birth_year"],
        "player_squad": ["player_squad_id", "player_id", "squad_id", "pos_raw", "pos_primary", "pos_secondary",
                         "age", "matches_played", "starts", "minutes", "nineties"],
        "player_stats": ["player_squad_id"] + stats,
    }
    ml_columns = ML_CONTEXT_COLUMNS + ml_feature_columns()

    args.out_full.mkdir(parents=True, exist_ok=True)
    args.out_ml.mkdir(parents=True, exist_ok=True)
    for name, table_rows in tables.items():
        write_csv(args.out_full / f"{name}.csv", columns[name], table_rows)
    write_csv(args.out_ml / "player_stats_ml.csv", ml_columns, ml_rows)
    write_columns_doc(args.columns_doc, load_descriptions(args.columns_txt))

    print(f"bd_full -> {args.out_full}")
    for name, table_rows in tables.items():
        print(f"  {name + '.csv':<18} {len(table_rows):>5} rows, {len(columns[name]):>3} columns")
    print(f"bd_ml   -> {args.out_ml / 'player_stats_ml.csv'}")
    print(f"  {len(ml_rows)} of {len(rows)} rows (minutes >= {args.min_minutes:g}), {len(ml_columns)} columns "
          f"({len(ml_columns) - len(ML_CONTEXT_COLUMNS)} features)")
    print(f"column dictionary -> {args.columns_doc}")


if __name__ == "__main__":
    main()
