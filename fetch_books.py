"""
fetch_books.py
--------------
Fetches a list of books from the Open Library public API (no key needed),
stores them in a local SQLite database, and prints what's inside.

Run:  python3 fetch_books.py
"""

import json
import sqlite3
import urllib.request

API_URL = "https://openlibrary.org/subjects/programming.json?limit=15"
FALLBACK_JSON = "books_sample.json"  # captured API response, used if offline
DB_PATH = "books.db"


def fetch_books():
    """Pull the book list from the API and return it as a list of dicts.

    Falls back to a locally saved copy of the API response if there's no
    network, so the rest of the pipeline can still be demoed offline.
    """
    try:
        with urllib.request.urlopen(API_URL, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        source = "live API"
    except (urllib.error.URLError, TimeoutError, OSError):
        with open(FALLBACK_JSON, encoding="utf-8") as f:
            payload = json.load(f)
        source = f"local fallback ({FALLBACK_JSON})"

    print(f"Data source: {source}")

    books = []
    for work in payload.get("works", []):
        authors = ", ".join(a["name"] for a in work.get("authors", []))
        # The API gives "first_publish_year", which may be missing for some works.
        year = work.get("first_publish_year")
        books.append({
            "title": work.get("title", "Unknown"),
            "author": authors or "Unknown",
            "publication_year": year if year is not None else 0,
        })
    return books


def save_to_db(books, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT NOT NULL,
            author          TEXT,
            publication_year INTEGER
        )
    """)
    cur.execute("DELETE FROM books")  # keep the table fresh on re-runs
    cur.executemany(
        "INSERT INTO books (title, author, publication_year) VALUES (:title, :author, :publication_year)",
        books,
    )
    conn.commit()
    conn.close()


def display_books(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    rows = cur.execute(
        "SELECT title, author, publication_year FROM books ORDER BY publication_year"
    ).fetchall()
    conn.close()

    print(f"\n{'Title':<45} {'Author':<30} {'Year'}")
    print("-" * 82)
    for title, author, year in rows:
        print(f"{title:<45.45} {author:<30.30} {year or 'n/a'}")


if __name__ == "__main__":
    books = fetch_books()
    print(f"Fetched {len(books)} books from the API.")
    save_to_db(books)
    print(f"Saved to {DB_PATH}.")
    display_books()
