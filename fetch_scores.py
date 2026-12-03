"""
fetch_scores.py
---------------
1. Fetches student test scores from the (mock) API.
2. Calculates the average score.
3. Draws a bar chart of scores per student and saves it as scores_bar_chart.png.

Needs: matplotlib  ->  pip install matplotlib
Run mock_student_api.py first, then:  python3 fetch_scores.py
"""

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
