import json
import os
import re
from datetime import datetime

HISTORY_FILE = "data/interview_history.json"

FILLER_WORDS = ["um", "uh", "like", "basically", "actually", "you know", "kind of", "sort of"]


def get_score(feedback_text):
    """Finds 'SCORE: 7/10' in the AI feedback and returns 7.0 (or None)."""
    match = re.search(r"SCORE:\s*(\d+(?:\.\d+)?)", feedback_text)
    return float(match.group(1)) if match else None


def count_fillers(answer):
    """Returns a dict like {'basically': 2, 'um': 1} for filler words used."""
    found = {}
    text = answer.lower()
    for word in FILLER_WORDS:
        count = len(re.findall(r"\b" + re.escape(word) + r"\b", text))
        if count:
            found[word] = count
    return found


def load_sessions():
    """Returns saved sessions, or an empty list if the file is missing, empty or broken."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def save_session(name, role, interview_type, history):
    os.makedirs("data", exist_ok=True)
    sessions = load_sessions()

    scores = [h["score"] for h in history if h.get("score") is not None]
    average = round(sum(scores) / len(scores), 1) if scores else None

    sessions.append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "name": name,
        "role": role,
        "type": interview_type,
        "average_score": average,
        "history": history,
    })

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, indent=2)