"""
mock_student_api.py
-------------------
The assignment says "fetch the data from an API". There is no public API
serving student test scores (for obvious privacy reasons), so this is a tiny
stand-in: a local REST endpoint that serves a JSON list of students and scores.
Start it first, then run fetch_scores.py in a second terminal.

Run:  python3 mock_student_api.py        # serves on http://127.0.0.1:8000
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

STUDENTS = [
    {"name": "Aarav",  "subject": "Maths",     "score": 88},
    {"name": "Priya",  "subject": "Maths",     "score": 92},
    {"name": "Rohan",  "subject": "Maths",     "score": 74},
    {"name": "Sneha",  "subject": "Maths",     "score": 81},
    {"name": "Karan",  "subject": "Maths",     "score": 67},
    {"name": "Meera",  "subject": "Maths",     "score": 95},
    {"name": "Dev",    "subject": "Maths",     "score": 58},
    {"name": "Isha",   "subject": "Maths",     "score": 79},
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
