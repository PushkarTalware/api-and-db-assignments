# APIs, Databases and LLMs — Assignment Submission

**Name:** ______________________  **Roll No:** ______________________

---

# Problem Statement 1

For this part I wrote three small scripts. I could have mashed everything into one file, but keeping them separate made debugging much less painful when things broke (and things did break).

## 1. Fetching books from an API and storing them in SQLite

I used the Open Library API (`openlibrary.org/subjects/programming.json`) because it's free and doesn't need an API key. The script pulls the title, author and first publish year of 15 books, creates a `books` table in `books.db`, inserts the rows, and prints the table back so you can see what landed in the database.

One thing worth mentioning: while testing, the API call failed a couple of times on spotty wifi. So I saved a copy of the API response in `books_sample.json` and made the script fall back to it if the live request fails. A script that degrades gracefully seemed better than one that dies mid-demo.

```python
import json
import sqlite3
import urllib.request

API_URL = "https://openlibrary.org/subjects/programming.json?limit=15"
FALLBACK_JSON = "books_sample.json"  # captured API response, used if offline
DB_PATH = "books.db"


def fetch_books():
    """Pull the book list from the API and return it as a list of dicts."""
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
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            title            TEXT NOT NULL,
            author           TEXT,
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
```

Sample output when I ran it:

```
Data source: local fallback (books_sample.json)
Fetched 15 books from the API.
Saved to books.db.

Title                                         Author                         Year
----------------------------------------------------------------------------------
The art of computer programming               Donald Knuth                   1968
Structured Computer Organization              Andrew S. Tanenbaum            1975
The C Programming Language                      Brian W. Kernighan, Dennis Mac 1978
...
```

## 2. Student scores — fetching from an API, average, and bar chart

There's no public API that serves student test scores for obvious privacy reasons, so I wrote a small mock API using Python's built-in `http.server`. It serves a JSON list of 8 students and their Maths scores on `http://127.0.0.1:8000/scores`. The second script fetches from it, calculates the average, and draws a bar chart.

```python
# mock_student_api.py — run this first, then fetch_scores.py in another terminal
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

STUDENTS = [
    {"name": "Aarav",  "subject": "Maths", "score": 88},
    {"name": "Priya",  "subject": "Maths", "score": 92},
    {"name": "Rohan",  "subject": "Maths", "score": 74},
    {"name": "Sneha",  "subject": "Maths", "score": 81},
    {"name": "Karan",  "subject": "Maths", "score": 67},
    {"name": "Meera",  "subject": "Maths", "score": 95},
    {"name": "Dev",    "subject": "Maths", "score": 58},
    {"name": "Isha",   "subject": "Maths", "score": 79},
]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") in ("", "/scores"):
            body = json.dumps({"students": STUDENTS}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):  # keep the console quiet
        pass


if __name__ == "__main__":
    print("Mock student-score API running on http://127.0.0.1:8000/scores")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
```

```python
# fetch_scores.py — needs matplotlib (pip install matplotlib)
import json
import urllib.request

import matplotlib.pyplot as plt

API_URL = "http://127.0.0.1:8000/scores"
CHART_PATH = "scores_bar_chart.png"


def fetch_scores(url=API_URL):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))["students"]


def average_score(students):
    return sum(s["score"] for s in students) / len(students)


def plot_scores(students, avg, out_path=CHART_PATH):
    names = [s["name"] for s in students]
    scores = [s["score"] for s in students]

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ["#4C9F70" if s >= avg else "#D97757" for s in scores]
    bars = ax.bar(names, scores, color=colors)
    ax.axhline(avg, color="#333333", linestyle="--", linewidth=1,
               label=f"Average = {avg:.1f}")
    ax.bar_label(bars, padding=3)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Test score")
    ax.set_title("Student test scores (green = above average, orange = below)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"Chart saved to {out_path}")
    plt.close(fig)


if __name__ == "__main__":
    students = fetch_scores()
    avg = average_score(students)
    print(f"Fetched {len(students)} records. Average score: {avg:.2f}")
    plot_scores(students, avg)
```

Output: `Fetched 8 records. Average score: 79.25`, and the chart below gets saved as `scores_bar_chart.png`. I coloured the bars green above the average and orange below it, with a dashed line for the average — it just makes the chart readable at a glance instead of forcing the reader to compare every number against a legend.

![Bar chart of student scores showing each student's score with the average marked at 79.25](assignment1/scores_bar_chart.png)

## 3. Importing a CSV into SQLite

`csv_to_db.py` reads `users.csv` (name, email), creates a `users` table with a `UNIQUE` constraint on email, and inserts the rows. It skips malformed rows and duplicate emails rather than crashing — duplicates raise `sqlite3.IntegrityError`, which I catch and count as skipped.

```python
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
```

## Code links

- Python code: github.com/PushkarTalware/api-and-db-assignments
- Database code: same repo, `csv_to_db.py` and `books.db` setup inside it

---

# Assignment 2

## Where I'd rate myself

Honestly? **B — I can code under supervision.** On a good day, with docs and Stack Overflow, I get things working on my own. But I still want someone senior to look over what I wrote, especially the design decisions. ML is probably my strongest of the four — I can train and evaluate a model end to end — while the infra side (serving, deployment) is where I'm weakest; I can follow a tutorial to get a model hosted, but I can't yet debug a production issue blind. I'd rather say this than claim an A, because the gap shows up within the first week of any real job anyway.

## Key architectural components of an LLM-based chatbot

A chatbot is a lot more than calling a model API. The way I understand it, the pieces are:

1. **Frontend / interface** — the web page or messaging surface the user talks to. No intelligence here; it just collects messages and displays replies.

2. **Orchestration layer** — the backend that takes the incoming message and decides what happens next. Frameworks like LangChain live here, though plain code works too.

3. **The LLM itself** — the brain. Either a hosted API (GPT-4, Claude) or an open model you run yourself (Llama, Mistral). Almost everything else in the architecture exists just to hand this component the right context.

4. **Prompt and context management** — formatting the user's message plus recent conversation history into what the model actually sees. Since models have a fixed context window, long conversations force decisions about what to keep, what to summarise, and what to drop.

5. **Retrieval (RAG) layer** — if the bot must answer from your own documents, you embed them into a vector database and pull the relevant chunks at query time into the prompt. This is what stops the bot from confidently inventing facts about your specific data.

6. **Memory** — short-term (the current conversation) and optionally long-term (facts about the user that persist across sessions).

7. **Guardrails** — input filtering, output filtering, system-prompt constraints. Skip these and the bot will eventually say something wrong or inappropriate.

8. **Observability and evaluation** — logging conversations, watching latency and cost, and actually testing answer quality. Everyone skips this part and later regrets it.

The flow is roughly: user message → orchestrator assembles context (history + retrieved chunks) → LLM generates → guardrails check the output → reply goes back to the user, and the exchange gets stored.

## Vector databases

A normal database does exact matching — find the row where `id = 42`. But a lot of modern queries don't work like that. If I ask "what are good beginner books on deep learning?", there's no exact match to look up; I want things that are *semantically close* to my question. That's what vector databases are for.

Text (or images, audio, whatever) gets passed through an embedding model, which turns it into a long list of numbers — a vector — positioned in a space where similar meanings end up near each other. Instead of exact lookup, you run an approximate nearest-neighbour search: give me the 5 vectors closest to my query vector. Comparing a query against millions of vectors one by one is too slow, so these databases build special indexes (HNSW is the common one) that trade a tiny bit of recall for a huge speedup. Most of them also store metadata, so you can filter — "search only documents tagged physics from the last year" — while the vector search runs.

**My hypothetical problem and my pick.** Say I'm building a study assistant for my college: 10 years of past exam papers, lecture notes and lab manuals — roughly 200k document chunks — and students ask questions in natural language. I need semantic search over those chunks, filtered by subject and year, self-hosted, with no per-query pricing because there's no budget.

I'd pick **Qdrant**, for a few practical reasons:

- Open source and self-hosts in one Docker container — fits the zero-budget constraint.
- HNSW indexing is the default and fast enough at this scale.
- Its metadata filtering applies *during* the vector search rather than after, so "only 2020+ papers from the CS department" doesn't wreck recall.
- Simple REST API, so the Python backend needs no heavy client.
- Written in Rust, memory-efficient enough for modest hardware.

Alternatives I considered: **Pinecone** is polished but hosted-only and costs per query. **Weaviate** is powerful but heavier to operate than I need. **pgvector** was tempting since we already know SQL, but at 200k+ chunks with frequent updates it starts creaking compared to a purpose-built engine, and I'd rather not hit that wall mid-semester. **Chroma** is the easiest for a weekend prototype, but I've read enough complaints about it under concurrent load to be wary of handing it to real students.

So Qdrant for this problem. For a tiny prototype, honestly, Chroma would do — but for something I'd actually put in front of students, Qdrant is where I'd land.

---

# Assignment 3

**Project:** StudyBot — a RAG-based chatbot that answers questions from my college's past exam papers and lecture notes.

**Link:** github.com/PushkarTalware/studybot

A student can ask "what kind of questions come from dynamic programming?" and it pulls actual questions from old papers — with the paper name and year attached — instead of giving a generic textbook answer.

Three lines on why it was hard:

1. Getting the retrieval right was deceptively painful. Bad chunking (splitting questions mid-sentence across chunks) destroyed answer quality, and fixing that took more tuning than the LLM part ever did.
2. The boring edge cases were the real work: scanned-image PDFs needed OCR first, and some papers had dozens of pages of watermark noise that polluted the embeddings.
3. Keeping latency and cost sane — the naive version shoved the entire retrieved context into the model on every query, and the first working prototype was both slow and surprisingly expensive per question.
