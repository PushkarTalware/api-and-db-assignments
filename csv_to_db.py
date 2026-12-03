"""
csv_to_db.py
------------
Reads user info (name, email) from a CSV file and inserts it into a SQLite
database table, skipping bad rows instead of crashing on them.

Run:  python3 csv_to_db.py
"""

import csv
import sqlite3

CSV_PATH = "users.csv"
DB_PATH = "users.db"


def import_csv(csv_path=CSV_PATH, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT NOT NULL,
            email TEXT UNIQUE
        )
    """)

    inserted, skipped = 0, 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name, email = (row.get("name") or "").strip(), (row.get("email") or "").strip()
            if not name or "@" not in email:
                skipped += 1
                continue
            try:
                cur.execute("INSERT INTO users (name, email) VALUES (?, ?)", (name, email))
                inserted += 1
            except sqlite3.IntegrityError:  # duplicate email
                skipped += 1

    conn.commit()
    rows = cur.execute("SELECT id, name, email FROM users").fetchall()
    conn.close()

    print(f"Inserted {inserted} rows, skipped {skipped}. Table now has {len(rows)} users:\n")
    for uid, name, email in rows:
        print(f"  {uid:>3}  {name:<20} {email}")


if __name__ == "__main__":
    import_csv()
