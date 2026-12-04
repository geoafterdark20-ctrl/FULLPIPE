"""Step 1: Daily Topic Discovery, Scoring & SQLite History Database."""

import json
import random
import re
import sqlite3
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

CURATED_TOPIC_BANK: List[Dict[str, Any]] = [
    {
        "topic": "Why Is the Strait of Malacca So Important?",
        "angle": "Narrow 2.7 km shipping bottleneck carrying a quarter of global trade and most of East Asia's oil",
        "category": "geopolitical_chokepoints",
        "wikipedia_query": "Strait of Malacca",
        "curiosity": 9.4,
        "visual": 9.6,
        "factual": 9.5,
        "appeal": 9.4,
    },
    {
        "topic": "How Many Countries Fit Inside Africa?",
        "angle": "Mercator map distortion hides how China, the USA, India, and Europe all fit inside Africa simultaneously",
        "category": "scale_comparisons",
        "wikipedia_query": "Africa",
        "curiosity": 9.6,
        "visual": 9.8,
        "factual": 9.5,
        "appeal": 9.7,
    },
    {
        "topic": "Why The Sahara Desert Was NEVER Always Sand",
        "angle": "Every 20,000 years Earth's axial wobble turns the Sahara from hyper-arid dunes into lush lakes and rivers",
        "category": "historical_border_myths",
        "wikipedia_query": "African humid period",
        "curiosity": 9.5,
        "visual": 9.6,
        "factual": 9.4,
        "appeal": 9.5,
    },
    {
        "topic": "Why Does China Have Only ONE Time Zone?",
        "angle": "Five geographic time zones compressed into Beijing Time, making western Xinjiang sunrises happen at 10 AM",
        "category": "south_asia_and_eurasia",
        "wikipedia_query": "Time in China",
        "curiosity": 9.5,
        "visual": 9.5,
        "factual": 9.6,
        "appeal": 9.6,
    },
    {
        "topic": "Why The Netherlands Built A New Province Out Of The Sea",
        "angle": "Flevoland—the world's largest artificial island reclaimed from the Zuiderzee",
        "category": "megaprojects_and_nature",
        "wikipedia_query": "Flevoland",
        "curiosity": 9.5,
        "visual": 9.7,
        "factual": 9.4,
        "appeal": 9.3,
    },
    {
        "topic": "Why Portugal and Spain Divided The ENTIRE World In 1494",
        "angle": "The Treaty of Tordesillas meridian line that explains why Brazil speaks Portuguese",
        "category": "historical_border_myths",
        "wikipedia_query": "Treaty of Tordesillas",
        "curiosity": 9.3,
        "visual": 9.6,
        "factual": 9.5,
        "appeal": 9.4,
    },
    {
        "topic": "Why Istanbul Sits On TWO Continents",
        "angle": "The Bosphorus Strait dividing Europe and Asia while controlling Black Sea naval access",
        "category": "geopolitical_chokepoints",
        "wikipedia_query": "Istanbul",
        "curiosity": 9.1,
        "visual": 9.5,
        "factual": 9.4,
        "appeal": 9.3,
    },
    {
        "topic": "Why Chile Is So Ridiculously Long and Narrow",
        "angle": "4,270 km Pacific coastline pinched between the Andes mountains and Atacama desert",
        "category": "scale_comparisons",
        "wikipedia_query": "Geography of Chile",
        "curiosity": 9.2,
        "visual": 9.6,
        "factual": 9.1,
        "appeal": 9.4,
    },
    {
        "topic": "Why Switzerland Has NEVER Been Invaded In Over 200 Years",
        "angle": "Alpine fortress geography, armed neutrality, and rigged mountain tunnels",
        "category": "historical_border_myths",
        "wikipedia_query": "Swiss neutrality",
        "curiosity": 9.3,
        "visual": 9.4,
        "factual": 9.3,
        "appeal": 9.5,
    },
    {
        "topic": "Why ZERO Bridges Cross The Entire Amazon River",
        "angle": "Soft shifting floodplains, massive seasonal width swings, and sparse road networks across 6,400 km",
        "category": "megaprojects_and_nature",
        "wikipedia_query": "Amazon River",
        "curiosity": 9.5,
        "visual": 9.5,
        "factual": 9.4,
        "appeal": 9.6,
    },
]

STOPWORDS = {
    "why", "the", "a", "an", "is", "are", "was", "were", "to", "of", "in",
    "on", "for", "from", "with", "and", "or", "how", "what", "where", "who",
    "belongs", "between", "behind", "inside", "out", "into", "two", "one",
    "never", "zero", "entire",
}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


class TopicDatabase:
    def __init__(self, db_path: Path, legacy_used_json: Optional[Path] = None):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        if legacy_used_json and legacy_used_json.exists():
            self._import_legacy_used(legacy_used_json)
        legacy_txt = self.db_path.parent.parent / "used_topics.txt"
        if legacy_txt.exists():
            self._import_legacy_txt(legacy_txt)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT UNIQUE NOT NULL,
                    angle TEXT DEFAULT '',
                    category TEXT DEFAULT 'general',
                    wikipedia_query TEXT DEFAULT '',
                    score REAL DEFAULT 0.0,
                    status TEXT DEFAULT 'queued',
                    created_at TEXT NOT NULL,
                    produced_at TEXT
                );
                CREATE TABLE IF NOT EXISTS production_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    episode_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    preset TEXT DEFAULT 'hybrid',
                    status TEXT NOT NULL,
                    duration_sec REAL DEFAULT 0.0,
                    qc_passed INTEGER DEFAULT 0,
                    youtube_id TEXT,
                    output_path TEXT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT
                );
                CREATE TABLE IF NOT EXISTS error_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    episode_id TEXT,
                    topic TEXT,
                    stage TEXT,
                    error_message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _import_legacy_used(self, legacy_path: Path) -> None:
        try:
            items = json.loads(legacy_path.read_text(encoding="utf-8"))
            if isinstance(items, list):
                for t in items:
                    if isinstance(t, str) and t.strip():
                        self.mark_topic_produced(t.strip(), category="legacy_import")
        except Exception:
            pass

    def _import_legacy_txt(self, txt_path: Path) -> None:
        try:
            for line in txt_path.read_text(encoding="utf-8").splitlines():
                t = line.strip()
                if t:
                    self.mark_topic_produced(t, category="legacy_import")
        except Exception:
            pass

    def get_all_topics(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM topics ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def get_recent_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM production_runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def is_duplicate(self, candidate_topic: str, threshold: float = 0.58) -> bool:
        cand = re.sub(r"[^a-z0-9 ]+", "", (candidate_topic or "").lower()).strip()
        if any(bad in cand for bad in ("enclave", "exclave", "baarle", "border inside")):
            return True
        cand_toks = _tokens(cand)
        for row in self.get_all_topics():
            if row.get("status") not in ("produced", "running"):
                continue
            existing = re.sub(r"[^a-z0-9 ]+", "", row["topic"].lower()).strip()
            if not existing:
                continue
            if cand == existing or SequenceMatcher(None, cand, existing).ratio() >= threshold:
                return True
            ex_toks = _tokens(existing)
            if cand_toks and ex_toks:
                overlap = len(cand_toks & ex_toks) / min(len(cand_toks), len(ex_toks))
                if overlap >= 0.75:
                    return True
        return False

    def upsert_candidate(self, item: Dict[str, Any]) -> None:
        now = datetime.now().isoformat()
        score = round(
            (
                float(item.get("curiosity", 8.5))
                + float(item.get("visual", 8.5))
                + float(item.get("factual", 8.5))
                + float(item.get("appeal", 8.5))
            )
            / 4.0,
            2,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO topics (topic, angle, category, wikipedia_query, score, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'queued', ?)
                ON CONFLICT(topic) DO UPDATE SET
                    angle = excluded.angle,
                    category = excluded.category,
                    wikipedia_query = excluded.wikipedia_query,
                    score = excluded.score
                """,
                (
                    item["topic"].strip(),
                    item.get("angle", ""),
                    item.get("category", "general"),
                    item.get("wikipedia_query", item["topic"]),
                    score,
                    now,
                ),
            )

    def mark_topic_produced(self, topic: str, category: str = "general") -> None:
        now = datetime.now().isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO topics (topic, category, status, created_at, produced_at)
                VALUES (?, ?, 'produced', ?, ?)
                ON CONFLICT(topic) DO UPDATE SET
                    status = 'produced',
                    produced_at = excluded.produced_at
                """,
                (topic.strip(), category, now, now),
            )

    def record_run(
        self,
        episode_id: str,
        topic: str,
        preset: str,
        status: str,
        duration_sec: float = 0.0,
        qc_passed: bool = False,
        youtube_id: Optional[str] = None,
        output_path: str = "",
        started_at: Optional[str] = None,
    ) -> None:
        now = datetime.now().isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO production_runs
                (episode_id, topic, preset, status, duration_sec, qc_passed, youtube_id, output_path, started_at, finished_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    topic,
                    preset,
                    status,
                    duration_sec,
                    1 if qc_passed else 0,
                    youtube_id,
                    output_path,
                    started_at or now,
                    now,
                ),
            )

    def log_error(self, episode_id: str, topic: str, stage: str, error_message: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO error_logs (episode_id, topic, stage, error_message, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (episode_id, topic, stage, error_message[:2000], datetime.now().isoformat()),
            )


def discover_daily_topic(
    db: TopicDatabase,
    cfg: Dict[str, Any],
    llm_call_fn: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    """Selects a fresh non-duplicate geography topic optimized for Shorts retention & CTR."""
    threshold = min(float(cfg.get("discovery", {}).get("dedup_similarity_threshold", 0.58)), 0.62)
    categories = cfg.get("discovery", {}).get("categories") or [
        "scale_comparisons",
        "historical_border_myths",
        "geopolitical_chokepoints",
        "south_asia_and_eurasia",
        "megaprojects_and_nature",
    ]
    used_rows = [r for r in db.get_all_topics() if r.get("status") == "produced"]
    used_cats = [r.get("category") for r in used_rows if r.get("category") in categories]
    target_cat = min(categories, key=lambda c: used_cats.count(c))

    for item in CURATED_TOPIC_BANK:
        if not db.is_duplicate(item["topic"], threshold):
            db.upsert_candidate(item)

    if llm_call_fn is not None:
        used_titles = [r["topic"] for r in used_rows[-50:]]
        prompt = f"""
Propose 5 viral YouTube Shorts geography/history topics in category '{target_cat}'.

HIGH-PERFORMING CHANNEL RULES:
- Favor visual scale comparisons ("How Many Times Does X Fit Inside Y?"), myth-busting geography ("X Was NEVER Y"), strategic chokepoints (Hormuz, Malacca, Suez, Bosphorus), and high-engagement regions (South Asia, Russia, China, Europe, Africa).
- STRICTLY AVOID enclaves, exclaves, or "border inside a border" topics.
- Phrase each 'topic' as a sharp curiosity question or bold contrast hook with ONE capitalized power word (e.g., TWO, ONE, NEVER, ZERO, ENTIRE).
- Avoid repeating or closely resembling any of: {json.dumps(used_titles)}.

Return ONLY valid JSON:
{{
  "candidates": [
    {{
      "topic": "Why ...",
      "angle": "1-sentence visual & historical hook",
      "category": "{target_cat}",
      "wikipedia_query": "Exact Wikipedia article title",
      "curiosity": 9.4,
      "visual": 9.5,
      "factual": 9.4,
      "appeal": 9.4
    }}
  ]
}}
"""
        try:
            raw = llm_call_fn(prompt)
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
            parsed = json.loads(cleaned)
            for cand in parsed.get("candidates", []):
                t_val = (cand.get("topic") or "").strip()
                if t_val and not db.is_duplicate(t_val, threshold):
                    cand["category"] = cand.get("category") or target_cat
                    db.upsert_candidate(cand)
        except Exception:
            pass

    queued = [
        r
        for r in db.get_all_topics()
        if r.get("status") == "queued" and not db.is_duplicate(r["topic"], threshold)
    ]

    if not queued:
        for item in CURATED_TOPIC_BANK:
            alt_topic = f"{item['topic']} (Hidden Map & History Facts)"
            if not db.is_duplicate(alt_topic, threshold):
                queued.append({**item, "topic": alt_topic, "score": 8.8})
                break

    cat_matches = [q for q in queued if q.get("category") == target_cat]
    pool = cat_matches if cat_matches else queued
    rng = random.Random(datetime.now().strftime("%Y%m%d%H%M"))
    ranked = sorted(
        pool,
        key=lambda x: (float(x.get("score", 8.0)) + rng.uniform(-0.25, 0.25)),
        reverse=True,
    )
    return dict(ranked[0])
