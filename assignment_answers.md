# Assignment Answers

## Problem Statement 1 — API Data Retrieval, Processing, and CSV Import

All the code for this part lives in a single folder with four small scripts. I kept each script doing one job instead of cramming everything into one file, since that made it way easier to debug when something broke.

**1. Fetching books from an API and storing them in SQLite** — `fetch_books.py`

This one hits the Open Library public API (`https://openlibrary.org/subjects/programming.json`), which is nice because it needs no API key. It pulls title, author and first publish year for 15 books, creates a `books` table in `books.db` if it doesn't exist, and prints the table back out so you can see what's in it. One thing I ran into while testing: my college wifi blocked the request half the time, so I added a fallback that reads a saved copy of the API response (`books_sample.json`) when the live call fails. Figured a script that demos gracefully is better than one that crashes in front of the examiner.

**2. Student scores — average + bar chart** — `mock_student_api.py` + `fetch_scores.py`

There is no real public API that serves student test scores for obvious reasons, so I wrote a tiny mock API using Python's built-in `http.server` that serves a JSON list of 8 students and their Maths scores. `fetch_scores.py` fetches from it, computes the average (comes out to 79.25 with the sample data), and draws a bar chart with matplotlib. I coloured bars green above the average and orange below it, with a dashed line for the average, because it makes the chart readable at a glance. The chart is saved as `scores_bar_chart.png`.

**3. CSV import into SQLite** — `csv_to_db.py`

Reads `users.csv` (name, email), creates a `users` table with a `UNIQUE` constraint on email, and inserts the rows. It skips malformed rows and duplicate emails instead of dying — duplicate emails raise `sqlite3.IntegrityError` which I catch and count as "skipped". Running it on the included CSV prints 5 inserted, 0 skipped.

**Code links**

I don't have a public GitHub link for these yet — the plan is to push this folder to my own account before submission and update the links below:

- Python code: `https://github.com/<my-username>/data-assignments` (to be updated)
- Database code: same repo, the SQLite scripts above

## Assignment 2

**Where I'd rate myself**

Honestly, B — I can code under supervision. On a good day with documentation and Stack Overflow I get things working on my own, but I still want someone more experienced to review what I wrote, especially the design decisions. For ML specifically I'd say B leaning towards A on the training side, but C+ on the infra/deployment side — I can follow a tutorial to get a model served, but I can't yet debug a production issue blind. I'd rather say this than oversell myself, because the gap shows up within the first week of any job anyway.

**Key architectural components of an LLM-based chatbot (high level)**

A chatbot is more than just calling a model API. The way I understand it, the pieces are:

1. **Frontend / interface** — the web or messaging surface the user talks to. This part just collects messages and displays responses; it holds no intelligence.

2. **Orchestration layer** — the backend that receives the message, manages the conversation, and decides what to do next. This is usually where frameworks like LangChain or LlamaIndex sit, though you can also write it in plain code.

3. **The LLM itself** — the brain. Either a hosted API (GPT-4, Claude) or an open model you run yourself (Llama, Mistral). The rest of the architecture exists mostly to give this component the right context.

4. **Prompt and context management** — taking the user's message plus recent conversation history and formatting it into what the model actually sees. Handling long conversations means deciding what to keep, summarise, or drop, since models have a fixed context window.

5. **Retrieval (RAG) layer** — if the bot needs to answer from your own documents, you embed them into a vector database and retrieve the relevant chunks at query time, injecting them into the prompt. This is what stops the bot from hallucinating facts about your specific data.

6. **Memory** — short-term (the current conversation) and, optionally, long-term (facts about the user stored across sessions).

7. **Guardrails** — input filtering, output filtering, and system-prompt constraints. Without this, the bot will confidently say wrong or inappropriate things.

8. **Observability and evaluation** — logging conversations, tracking latency and cost, and testing whether answers are actually good. This is the part everyone skips and later regrets.

The flow is roughly: user message → orchestrator builds context (history + retrieved chunks) → LLM generates a response → guardrails check it → response goes back to the user, and the exchange is stored.

**Vector databases**

A normal database indexes exact values — find me row where `id = 42`. But a lot of modern data doesn't work that way. If I ask "what are good beginner books on deep learning?", there's no exact match; I want things that are *semantically close* to my question. A vector database stores embeddings — long lists of numbers produced by an embedding model that map text (or images, audio, whatever) into a space where similar meanings end up near each other. Instead of exact lookup, you do an approximate nearest-neighbour search: give me the 5 vectors closest to my query vector. Since brute-force comparing against millions of vectors is too slow, these databases build special indexes (HNSW is the common one) that make search fast at the cost of slightly imperfect recall — usually a fine trade-off.

Most vector databases also let you attach metadata and filter on it, so you can say "search only within documents tagged 'physics' from the last year".

**My hypothetical problem and my pick**

Say I'm building a study assistant for my college: 10 years of past exam papers, lecture notes and lab manuals — maybe 200k document chunks — and students ask questions in natural language. I need semantic search over these chunks, filtered by subject and year, with self-hosting (college infra, no budget for per-query pricing).

I'd pick **Qdrant**. The reasons:

- It's open source and self-hosts with a single Docker container, which fits the no-budget constraint.
- HNSW indexing is the default and it's genuinely fast for this scale.
- Its metadata filtering is good, and — this matters — filters apply *during* the vector search rather than as a slow post-filtering step, so "only 2020+ papers from the CS department" doesn't wreck recall.
- The API is simple REST, so my Python backend doesn't need a heavy client library.
- It's written in Rust and memory-efficient enough to run on modest hardware.

Alternatives I considered: **Pinecone** is great but hosted-only and costs money per query. **Weaviate** is powerful but feels heavier to operate than I need. **pgvector** (Postgres extension) is tempting because we already know SQL, but at 200k+ chunks with frequent updates it starts showing its limits compared to a purpose-built engine, and I'd rather not run into that wall mid-semester. **Chroma** is the easiest to start with but I've read enough complaints about it under concurrent load to be cautious.

So: Qdrant for this problem. For a weekend prototype with tiny data, honestly, Chroma would do fine — but for something I'd hand to real students, Qdrant is where I'd land.

## Assignment 3

**Project I'm proud of**

Link: `https://github.com/<my-username>/<project-repo>` (to be updated with my repo)

The project is a RAG-based chatbot that answers questions from my college's past exam papers and notes. A student asks "what kind of questions come from dynamic programming?" and it pulls actual questions from old papers, with the paper name and year attached, instead of giving a generic answer.

Three lines on why it was hard:

1. Getting the retrieval right was deceptively painful — chunking the PDFs badly (splitting mid-question) destroyed answer quality, and fixing that took more tuning than the LLM part ever did.
2. Handling the boring edge cases: PDFs that were scanned images needed OCR first, and some papers had 40 pages of watermark noise that polluted the embeddings.
3. Keeping costs and latency sane — naive implementations sent the whole retrieved context to the model on every query, and the first version was both slow and expensive per question.

*(Note: replace the repo link above with your actual project link before submitting.)*
