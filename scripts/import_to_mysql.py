"""Import the bd_full CSV tables into a MySQL database.

Creates the database (if needed), the five tables with primary and foreign
keys, loads the CSV files and checks the result. Existing tables are never
overwritten unless --recreate is given.

The password is never stored in this file: pass it with the MYSQL_PASSWORD
environment variable or type it when prompted.

Usage:
    python scripts/import_to_mysql.py --user root
    python scripts/import_to_mysql.py --user root --recreate
Requires: pip install pymysql cryptography
"""

import argparse
import csv
import getpass
import os
import sys
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]
BATCH_SIZE = 500

# Loading order follows the foreign keys, dropping uses the reverse order.
TABLES = ["competition", "squad", "player", "player_squad", "player_stats"]

TABLE_DDL = {
    "competition": """
        CREATE TABLE competition (
            competition_id   CHAR(36)    NOT NULL,
            competition_name VARCHAR(50) NOT NULL,
            PRIMARY KEY (competition_id),
            UNIQUE KEY uq_competition_name (competition_name)
        )""",
    "squad": """
        CREATE TABLE squad (
            squad_id       CHAR(36)     NOT NULL,
            squad_name     VARCHAR(100) NOT NULL,
            competition_id CHAR(36)     NOT NULL,
            PRIMARY KEY (squad_id),
            UNIQUE KEY uq_squad_name (squad_name),
            CONSTRAINT fk_squad_competition FOREIGN KEY (competition_id) REFERENCES competition (competition_id)
        )""",
    "player": """
        CREATE TABLE player (
            player_id          CHAR(36)     NOT NULL,
            player_name        VARCHAR(150) NOT NULL,
            player_name_search VARCHAR(150) NOT NULL,
            nation_code        CHAR(3)      NOT NULL,
            birth_year         SMALLINT UNSIGNED NOT NULL,
            PRIMARY KEY (player_id),
            UNIQUE KEY uq_player_name_birth (player_name, birth_year),
            KEY idx_player_name_search (player_name_search)
        )""",
    "player_squad": """
        CREATE TABLE player_squad (
            player_squad_id CHAR(36)  NOT NULL,
            player_id       CHAR(36)  NOT NULL,
            squad_id        CHAR(36)  NOT NULL,
            pos_raw         VARCHAR(4) NOT NULL,
            pos_primary     CHAR(2)   NOT NULL,
            pos_secondary   CHAR(2)   NULL,
            age             TINYINT UNSIGNED NOT NULL,
            matches_played  TINYINT UNSIGNED NOT NULL,
            starts          TINYINT UNSIGNED NOT NULL,
            minutes         SMALLINT UNSIGNED NOT NULL,
            nineties        DECIMAL(4,1) NOT NULL,
            PRIMARY KEY (player_squad_id),
            UNIQUE KEY uq_player_squad (player_id, squad_id),
            KEY idx_player_squad_squad (squad_id),
            KEY idx_player_squad_pos (pos_primary),
            KEY idx_player_squad_minutes (minutes),
            CONSTRAINT fk_player_squad_player FOREIGN KEY (player_id) REFERENCES player (player_id),
            CONSTRAINT fk_player_squad_squad FOREIGN KEY (squad_id) REFERENCES squad (squad_id)
        )""",
}


def read_table(csv_dir, table):
    path = csv_dir / f"{table}.csv"
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        # Empty cells are NULL (only pos_secondary has them).
        rows = [[value if value != "" else None for value in row] for row in reader]
    return header, rows


def player_stats_ddl(header):
    """Season totals are integers, per 90 values and rates are decimals."""
    per90 = {c for c in header if c.endswith("_per90")}
    columns = ["player_squad_id CHAR(36) NOT NULL"]
    for name in header[1:]:
        if name + "_per90" in per90:
            columns.append(f"{name} INT NOT NULL")
        else:
            columns.append(f"{name} DECIMAL(10,3) NOT NULL")
    columns.append("PRIMARY KEY (player_squad_id)")
    columns.append("CONSTRAINT fk_player_stats_player_squad FOREIGN KEY (player_squad_id) "
                   "REFERENCES player_squad (player_squad_id)")
    return "CREATE TABLE player_stats (\n    " + ",\n    ".join(columns) + "\n)"


def connect(args, database=None):
    return pymysql.connect(host=args.host, port=args.port, user=args.user, password=args.password,
                           database=database, charset="utf8mb4", autocommit=False)


def existing_tables(cursor, database):
    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (database,))
    return {row[0] for row in cursor.fetchall()}


def create_tables(cursor, header_stats):
    table_ddl = dict(TABLE_DDL, player_stats=player_stats_ddl(header_stats))
    for table in TABLES:
        cursor.execute(table_ddl[table] + " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")


def load_table(cursor, table, header, rows):
    columns = ", ".join(header)
    placeholders = ", ".join(["%s"] * len(header))
    sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
    for start in range(0, len(rows), BATCH_SIZE):
        cursor.executemany(sql, rows[start:start + BATCH_SIZE])


def scalar(cursor, sql):
    cursor.execute(sql)
    return cursor.fetchone()[0]


ORPHAN_CHECKS = {
    "squad without competition": "SELECT COUNT(*) FROM squad s LEFT JOIN competition c "
                                 "ON c.competition_id = s.competition_id WHERE c.competition_id IS NULL",
    "player_squad without player": "SELECT COUNT(*) FROM player_squad ps LEFT JOIN player p "
                                   "ON p.player_id = ps.player_id WHERE p.player_id IS NULL",
    "player_squad without squad": "SELECT COUNT(*) FROM player_squad ps LEFT JOIN squad s "
                                  "ON s.squad_id = ps.squad_id WHERE s.squad_id IS NULL",
    "player_stats without player_squad": "SELECT COUNT(*) FROM player_stats st LEFT JOIN player_squad ps "
                                         "ON ps.player_squad_id = st.player_squad_id "
                                         "WHERE ps.player_squad_id IS NULL",
    "player_squad without player_stats": "SELECT COUNT(*) FROM player_squad ps LEFT JOIN player_stats st "
                                         "ON st.player_squad_id = ps.player_squad_id "
                                         "WHERE st.player_squad_id IS NULL",
}


def verify(cursor, expected_counts):
    problems = []
    for table, expected in expected_counts.items():
        count = scalar(cursor, f"SELECT COUNT(*) FROM {table}")
        if count != expected:
            problems.append(f"{table}: {count} rows in MySQL, {expected} in the CSV")
    for label, sql in ORPHAN_CHECKS.items():
        count = scalar(cursor, sql)
        if count:
            problems.append(f"{count} {label}")
    return problems


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default=os.environ.get("MYSQL_PASSWORD"),
                        help="default: MYSQL_PASSWORD environment variable, otherwise asked in the terminal")
    parser.add_argument("--database", default="ai_scout_buddy")
    parser.add_argument("--csv-dir", type=Path, default=ROOT / "bd_full")
    parser.add_argument("--recreate", action="store_true",
                        help="drop and recreate the five tables if they already exist")
    args = parser.parse_args()
    if args.password is None:
        args.password = getpass.getpass(f"MySQL password for {args.user}@{args.host}: ")
    return args


def main():
    args = parse_args()
    data = {table: read_table(args.csv_dir, table) for table in TABLES}

    server = connect(args)
    with server.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{args.database}` DEFAULT CHARACTER SET utf8mb4")
    server.close()

    connection = connect(args, args.database)
    try:
        with connection.cursor() as cursor:
            present = existing_tables(cursor, args.database) & set(TABLES)
            if present and not args.recreate:
                sys.exit(f"Tables already exist in {args.database}: {sorted(present)}. "
                         "Use --recreate to replace them.")
            for table in reversed(TABLES):
                cursor.execute(f"DROP TABLE IF EXISTS {table}")

            create_tables(cursor, data["player_stats"][0])
            for table in TABLES:
                header, rows = data[table]
                load_table(cursor, table, header, rows)

            problems = verify(cursor, {table: len(rows) for table, (_, rows) in data.items()})
            if problems:
                connection.rollback()
                sys.exit("Verification failed, rows were rolled back:\n" + "\n".join(problems))
        connection.commit()
    finally:
        connection.close()

    print(f"Imported into {args.user}@{args.host}:{args.port}/{args.database}")
    for table in TABLES:
        header, rows = data[table]
        print(f"  {table:<14} {len(rows):>5} rows, {len(header):>3} columns")


if __name__ == "__main__":
    main()
