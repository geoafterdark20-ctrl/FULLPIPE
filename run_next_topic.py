from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import requests

BASE_DIR = Path(__file__).resolve().parent
USED_FILE = BASE_DIR / "used_topics.txt"
TRENDS_RSS_URL = "https://trends.google.com/trending/rss?geo=US"


def load_used() -> set[str]:
    if not USED_FILE.exists():
        return set()
    return {ln.strip().lower() for ln in USED_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()}


def fetch_trends() -> list[str]:
    r = requests.get(TRENDS_RSS_URL, timeout=15)
    r.raise_for_status()
    root = ET.fromstring(r.text)
    return [
        re.sub(r"\s+", " ", item.text).strip()
        for item in root.findall("./channel/item/title")
        if item.text and item.text.strip()
    ]


def main() -> int:
    used = load_used()
    trends = fetch_trends()
    topic = ""
    for raw in trends:
        candidate = f"Geography & History Behind {raw}"
        if candidate.lower() not in used and raw.lower() not in used:
            topic = candidate
            break

    if not topic:
        print("No new trending topics found.")
        return 0

    print(f"Producing today's trending topic: {topic}")
    res = subprocess.run(
        [sys.executable, str(BASE_DIR / "geoshorts_autopilot.py"), "produce", "--topic", topic, "--format", "mp4", "--skip-upload"],
        cwd=str(BASE_DIR),
    )
    if res.returncode == 0:
        with USED_FILE.open("a", encoding="utf-8") as f:
            f.write(topic + "\n")
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
