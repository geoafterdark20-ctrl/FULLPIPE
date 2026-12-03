from pathlib import Path
import json
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
import requests

BASE_DIR = Path(__file__).resolve().parent
USED_TXT = BASE_DIR / "used_topics.txt"
USED_JSON = BASE_DIR / "used_topics.json"
TOPICS_DB = BASE_DIR / "data" / "topics.db"
TRENDS_RSS_URL = "https://trends.google.com/trending/rss?geo=US"
PREFIX = "Geography & History Behind "


def normalize(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def load_used() -> set[str]:
    used: set[str] = set()

    def add_topic(val: str) -> None:
        norm = normalize(val)
        if not norm:
            return
        used.add(norm)
        pref_norm = normalize(f"{PREFIX}{val}")
        if pref_norm:
            used.add(pref_norm)
        if norm.startswith("geography history behind "):
            used.add(norm.removeprefix("geography history behind ").strip())

    if USED_TXT.exists():
        for line in USED_TXT.read_text(encoding="utf-8").splitlines():
            if line.strip():
                add_topic(line.strip())

    if USED_JSON.exists():
        try:
            data = json.loads(USED_JSON.read_text(encoding="utf-8"))
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, str):
                        add_topic(item)
                    elif isinstance(item, dict) and item.get("topic"):
                        add_topic(str(item["topic"]))
        except Exception:
            pass

    if TOPICS_DB.exists():
        try:
            conn = sqlite3.connect(str(TOPICS_DB))
            cur = conn.cursor()
            for table in ("topics", "runs", "topic_history", "produced_topics"):
                exists = cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()
                if exists:
                    cols = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
                    if "topic" in cols:
                        for (t_val,) in cur.execute(f"SELECT topic FROM {table} WHERE topic IS NOT NULL").fetchall():
                            add_topic(str(t_val))
            conn.close()
        except Exception:
            pass

    return used


def fetch_trends() -> list[str]:
    r = requests.get(TRENDS_RSS_URL, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    return [
        re.sub(r"\s+", " ", item.text).strip()
        for item in root.findall("./channel/item/title")
        if item.text and item.text.strip()
    ]


def append_used_topic(topic: str) -> None:
    existing_txt = (
        [ln.strip() for ln in USED_TXT.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if USED_TXT.exists()
        else []
    )
    if normalize(topic) not in {normalize(x) for x in existing_txt}:
        with USED_TXT.open("a", encoding="utf-8") as f:
            if USED_TXT.exists() and USED_TXT.stat().st_size > 0:
                last_bytes = USED_TXT.read_bytes()[-1:]
                if last_bytes != b"\n":
                    f.write("\n")
            f.write(topic + "\n")

    existing_json: list[str] = []
    if USED_JSON.exists():
        try:
            loaded = json.loads(USED_JSON.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing_json = [str(x) for x in loaded]
        except Exception:
            existing_json = []

    if normalize(topic) not in {normalize(x) for x in existing_json}:
        existing_json.append(topic)
        USED_JSON.write_text(json.dumps(existing_json, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    used = load_used()
    trends = fetch_trends()
    topic = ""

    for raw in trends:
        candidate = f"{PREFIX}{raw}"
        if normalize(candidate) not in used and normalize(raw) not in used:
            topic = candidate
            break

    if not topic:
        print("No new trending topics found.")
        return 0

    print(f"Producing today's trending topic: {topic}")
    cmd = [
        sys.executable,
        str(BASE_DIR / "geoshorts_autopilot.py"),
        "produce",
        "--topic",
        topic,
        "--format",
        "mp4",
        "--skip-upload",
    ]
    res = subprocess.run(cmd, cwd=str(BASE_DIR))
    if res.returncode == 0:
        append_used_topic(topic)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
