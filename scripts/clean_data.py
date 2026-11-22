"""Clean the raw 2021-2022 player stats CSV.

Fixes applied (every change is recorded in cleaning_log.csv):
  1. Decode the file as cp1252 and save it as UTF-8 (fixes e.g. "Aguero" -> "Agüero").
  2. Restore player names that lost characters when the source was exported
     (e.g. "Marcelo Brozovi?" -> "Marcelo Brozović").
  3. Treat Born == 0 as missing, then fill missing Nation / Born from the
     2022-2023 file (used only as a lookup, no stats are taken from it).
  4. Derive a missing Age from Born.
  5. Validate the result (no empty cells, valid positions, numeric stats,
     unique player + squad rows). Nothing is written if validation fails.

Usage:
    python scripts/clean_data.py
"""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "Data"

RAW_ENCODING = "cp1252"
RAW_DELIMITER = ";"
SEASON_START_YEAR = 2021

TEXT_COLUMNS = ["Player", "Nation", "Pos", "Squad", "Comp"]
VALID_POSITIONS = {"DF", "DFFW", "DFMF", "FW", "FWDF", "FWMF", "GK", "GKMF", "MF", "MFDF", "MFFW"}

# The source replaced characters it could not encode with "?". They cannot be
# recovered from the file, so the correct spelling is listed by hand.
NAME_FIXES = {
    "?tefan Radu": "Ștefan Radu",
    "?ukasz Fabia?ski": "Łukasz Fabiański",
    "?ukasz Skorupski": "Łukasz Skorupski",
    "Adam Maruši?": "Adam Marušić",
    "Adrian Grbi?": "Adrian Grbić",
    "Albert Gu?mundsson": "Albert Guðmundsson",
    "Aleksa Terzi?": "Aleksa Terzić",
    "Aleš Mat?j?": "Aleš Matějů",
    "Alfre? Finnbogason": "Alfreð Finnbogason",
    "Andrej Kramari?": "Andrej Kramarić",
    "Ante Rebi?": "Ante Rebić",
    "Arnór Sigur?sson": "Arnór Sigurðsson",
    "Asmir Begovi?": "Asmir Begović",
    "Bart?omiej Dr?gowski": "Bartłomiej Drągowski",
    "Bartosz Bereszy?ski": "Bartosz Bereszyński",
    "Boris Radunovi?": "Boris Radunović",
    "Ciprian T?t?ru?anu": "Ciprian Tătărușanu",
    "Danijel Petkovi?": "Danijel Petković",
    "Darko Lazovi?": "Darko Lazović",
    "Dimitrije Kamenovi?": "Dimitrije Kamenović",
    "Domagoj Bradari?": "Domagoj Bradarić",
    "Domen ?rnigoj": "Domen Črnigoj",
    "Duje ?aleta-Car": "Duje Ćaleta-Car",
    "Dušan Vlahovi?": "Dušan Vlahović",
    "Edin D?eko": "Edin Džeko",
    "Erhan Mašovi?": "Erhan Mašović",
    "Ermedin Demirovi?": "Ermedin Demirović",
    "Ermin Bi?ak?i?": "Ermin Bičakčić",
    "Filip ?uri?i?": "Filip Đuričić",
    "Filip Benkovi?": "Filip Benković",
    "Filip Kosti?": "Filip Kostić",
    "Ionu? Radu": "Ionuț Radu",
    "Ivan Ili?": "Ivan Ilić",
    "Ivan Periši?": "Ivan Perišić",
    "Ivan Radovanovi?": "Ivan Radovanović",
    "Ivan Rakiti?": "Ivan Rakitić",
    "Ivo Grbi?": "Ivo Grbić",
    "Josip Ili?i?": "Josip Iličić",
    "Josip Staniši?": "Josip Stanišić",
    "Jóhann Berg Gu?mundsson": "Jóhann Berg Guðmundsson",
    "Kristijan Jaki?": "Kristijan Jakić",
    "Krzysztof Pi?tek": "Krzysztof Piątek",
    "Lion Semi?": "Lion Semić",
    "Luka Jovi?": "Luka Jović",
    "Luka Milivojevi?": "Luka Milivojević",
    "Luka Modri?": "Luka Modrić",
    "Lukáš Hrádeck?": "Lukáš Hrádecký",
    "Marcelo Brozovi?": "Marcelo Brozović",
    "Marcin Bu?ka": "Marcin Bułka",
    "Marin Pongra?i?": "Marin Pongračić",
    "Mario Pašali?": "Mario Pašalić",
    "Marko Arnautovi?": "Marko Arnautović",
    "Marko Dmitrovi?": "Marko Dmitrović",
    "Mat?j Vydra": "Matěj Vydra",
    "Mateo Kova?i?": "Mateo Kovačić",
    "Matija Nastasi?": "Matija Nastasić",
    "Mihailo Risti?": "Mihailo Ristić",
    "Mijat Ga?inovi?": "Mijat Gaćinović",
    "Milan ?uri?": "Milan Đurić",
    "Miloš Pantovi?": "Miloš Pantović",
    "Milutin Osmaji?": "Milutin Osmajić",
    "Nemanja Maksimovi?": "Nemanja Maksimović",
    "Nemanja Mati?": "Nemanja Matić",
    "Nemanja Radonji?": "Nemanja Radonjić",
    "Nikola Kalini?": "Nikola Kalinić",
    "Nikola Maksimovi?": "Nikola Maksimović",
    "Nikola Milenkovi?": "Nikola Milenković",
    "Nikola Vlaši?": "Nikola Vlašić",
    "Nikola Vuk?evi?": "Nikola Vukčević",
    "Njegoš Petrovi?": "Njegoš Petrović",
    "Pavel Kade?ábek": "Pavel Kadeřábek",
    "Pawe? Dawidowicz": "Paweł Dawidowicz",
    "Pawe? Jaroszy?ski": "Paweł Jaroszyński",
    "Petar Stojanovi?": "Petar Stojanović",
    "Piotr Zieli?ski": "Piotr Zieliński",
    "Predrag Rajkovi?": "Predrag Rajković",
    "Przemys?aw Frankowski": "Przemysław Frankowski",
    "Przemys?aw P?acheta": "Przemysław Płacheta",
    "R?zvan Marin": "Răzvan Marin",
    "Rade Kruni?": "Rade Krunić",
    "Radu Dr?gu?in": "Radu Drăgușin",
    "Rafa? Gikiewicz": "Rafał Gikiewicz",
    "Samir Handanovi?": "Samir Handanović",
    "Sanjin Prci?": "Sanjin Prcić",
    "Saša Luki?": "Saša Lukić",
    "Sergej Milinkovi?-Savi?": "Sergej Milinković-Savić",
    "Stefan Mitrovi?": "Stefan Mitrović",
    "Stefan Savi?": "Stefan Savić",
    "Stevan Joveti?": "Stevan Jovetić",
    "Strahinja Pavlovi?": "Strahinja Pavlović",
    "Szymon ?urkowski": "Szymon Żurkowski",
    "Toma Baši?": "Toma Bašić",
    "Tomáš Sou?ek": "Tomáš Souček",
    "Uroš Ra?i?": "Uroš Račić",
    "Vanja Milinkovi?-Savi?": "Vanja Milinković-Savić",
    "Vlad Chiriche?": "Vlad Chiricheș",
    "Wojciech Szcz?sny": "Wojciech Szczęsny",
    "Zlatan Ibrahimovi?": "Zlatan Ibrahimović",
}


def read_raw(path):
    with open(path, encoding=RAW_ENCODING, newline="") as f:
        reader = csv.DictReader(f, delimiter=RAW_DELIMITER)
        rows = [{k: v.strip() for k, v in row.items()} for row in reader]
        return reader.fieldnames, rows


def is_missing(column, value):
    # Born == 0 is a placeholder the source uses when the year is unknown.
    return value == "" or (column == "Born" and value == "0")


class ChangeLog:
    def __init__(self):
        self.entries = []

    def add(self, row, column, old, new, reason):
        self.entries.append({"rk": row["Rk"], "player": row["Player"], "column": column,
                             "old": old, "new": new, "reason": reason})
        row[column] = new


def check_name_fix(lossy, fixed):
    """A fix must only replace the "?" positions, anything else is a typo."""
    if len(lossy) != len(fixed):
        return False
    return all(a == "?" or a == b for a, b in zip(lossy, fixed))


def fix_names(rows, log):
    invalid = [k for k, v in NAME_FIXES.items() if not check_name_fix(k, v)]
    if invalid:
        sys.exit(f"NAME_FIXES entries do not match their source name: {invalid}")

    unresolved = set()
    used = set()
    for row in rows:
        name = row["Player"]
        if "?" not in name:
            continue
        if name in NAME_FIXES:
            used.add(name)
            log.add(row, "Player", name, NAME_FIXES[name], "restored characters lost in export")
        else:
            unresolved.add(name)

    unused = set(NAME_FIXES) - used
    if unused:
        print(f"WARNING: {len(unused)} NAME_FIXES entries matched no row: {sorted(unused)}")
    return unresolved


def build_fallback_index(path):
    if not path.exists():
        print(f"WARNING: fallback file not found, missing values cannot be filled: {path}")
        return {}
    _, rows = read_raw(path)
    index = {}
    for row in rows:
        index.setdefault(row["Player"], []).append(row)
    return index


def fill_from_fallback(row, column, fallback, log):
    """Fill a missing value from the other season, only if it is unambiguous."""
    candidates = fallback.get(row["Player"], [])
    same_squad = [c for c in candidates if c["Squad"] == row["Squad"]]
    values = {c[column] for c in (same_squad or candidates) if not is_missing(column, c[column])}
    if len(values) == 1:
        log.add(row, column, row[column], values.pop(), "filled from 2022-2023 file")


def fill_missing(rows, fallback, log):
    for row in rows:
        for column in ("Nation", "Born"):
            if is_missing(column, row[column]):
                fill_from_fallback(row, column, fallback, log)
        if row["Age"] == "" and not is_missing("Born", row["Born"]):
            age = str(SEASON_START_YEAR - int(row["Born"]))
            log.add(row, "Age", "", age, f"estimated as {SEASON_START_YEAR} - Born")


def validate(fieldnames, rows):
    errors = []
    numeric = [c for c in fieldnames if c not in TEXT_COLUMNS]
    seen = set()
    for row in rows:
        who = f"{row['Rk']} {row['Player']}"
        for column in fieldnames:
            if is_missing(column, row[column]):
                errors.append(f"{who}: empty {column}")
        if row["Pos"] not in VALID_POSITIONS:
            errors.append(f"{who}: invalid Pos {row['Pos']!r}")
        for column in numeric:
            try:
                float(row[column])
            except ValueError:
                errors.append(f"{who}: non-numeric {column} {row[column]!r}")
        if "?" in row["Player"] or "?" in row["Squad"]:
            errors.append(f"{who}: '?' left in text")
        key = (row["Player"], row["Born"], row["Squad"])
        if key in seen:
            errors.append(f"{who}: duplicate player + squad")
        seen.add(key)
    return errors


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--input", type=Path, default=DATA_DIR / "2021-2022 Football Player Stats.csv")
    parser.add_argument("--fallback", type=Path, default=DATA_DIR / "2022-2023 Football Player Stats.csv",
                        help="other season, only used to fill missing Nation / Born")
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR / "cleaned")
    args = parser.parse_args()

    fieldnames, rows = read_raw(args.input)
    log = ChangeLog()

    unresolved = fix_names(rows, log)
    if unresolved:
        sys.exit(f"Names with '?' and no entry in NAME_FIXES: {sorted(unresolved)}")

    fill_missing(rows, build_fallback_index(args.fallback), log)

    errors = validate(fieldnames, rows)
    if errors:
        print("\n".join(errors[:50]))
        sys.exit(f"Validation failed ({len(errors)} problems), nothing written.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_path = args.output_dir / "player_stats_2021_2022_clean.csv"
    log_path = args.output_dir / "cleaning_log.csv"
    write_csv(cleaned_path, fieldnames, rows)
    write_csv(log_path, ["rk", "player", "column", "old", "new", "reason"], log.entries)

    by_reason = {}
    for entry in log.entries:
        by_reason[entry["reason"]] = by_reason.get(entry["reason"], 0) + 1
    print(f"{len(rows)} rows, {len(fieldnames)} columns -> {cleaned_path}")
    for reason, count in sorted(by_reason.items()):
        print(f"  {count:>4}  {reason}")
    print(f"change log -> {log_path}")


if __name__ == "__main__":
    main()
