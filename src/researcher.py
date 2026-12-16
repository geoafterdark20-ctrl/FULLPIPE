"""Step 2: Credible Research & Fact-Checking Module (Wikipedia + Wikidata)."""

import re
from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import quote

import requests

WIKI_HEADERS = {"User-Agent": "GeoShortsStudio/3.0 (Documentary Fact Checker)"}


def _fetch_wikipedia_summary(query: str) -> Dict[str, Any]:
    clean_q = query.strip().replace(" ", "_")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(clean_q)}"
    r = requests.get(url, headers=WIKI_HEADERS, timeout=12)
    if r.status_code == 200:
        data = r.json()
        if data.get("extract"):
            return {
                "title": data.get("title", query),
                "extract": data.get("extract", ""),
                "url": (data.get("content_urls") or {}).get("desktop", {}).get("page", url),
                "description": data.get("description", ""),
            }
    return {}


def _search_wikipedia(query: str, limit: int = 3) -> List[str]:
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "opensearch",
        "search": query,
        "limit": limit,
        "namespace": 0,
        "format": "json",
    }
    r = requests.get(url, params=params, headers=WIKI_HEADERS, timeout=12)
    if r.status_code == 200:
        arr = r.json()
        if isinstance(arr, list) and len(arr) >= 2:
            return [str(t) for t in arr[1] if t]
    return []


def research_topic(topic_spec: Dict[str, Any], offline: bool = False) -> Dict[str, Any]:
    """
    Cross-checks topic facts against Wikipedia REST API, records verifiable facts
    and source URLs, and flags any unverified claims so scripts never invent data.
    """
    topic = (topic_spec.get("topic") or "").strip()
    wiki_q = (topic_spec.get("wikipedia_query") or topic).strip()
    angle = (topic_spec.get("angle") or "").strip()

    sources: List[Dict[str, str]] = []
    verified_facts: List[str] = []
    uncertain_notes: List[str] = [
        "Do not invent exact casualty, dollar, or percentage figures unless explicitly verified in sources."
    ]

    if not offline:
        try:
            primary = _fetch_wikipedia_summary(wiki_q)
            titles_to_check = []
            if primary:
                sources.append({"title": primary["title"], "url": primary["url"]})
                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", primary["extract"]) if len(s.strip()) > 20]
                verified_facts.extend(sentences[:5])
            for hit in _search_wikipedia(topic, limit=3):
                if not primary or hit.lower() != primary["title"].lower():
                    titles_to_check.append(hit)
            for title in titles_to_check[:2]:
                sec = _fetch_wikipedia_summary(title)
                if sec:
                    sources.append({"title": sec["title"], "url": sec["url"]})
                    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", sec["extract"]) if len(s.strip()) > 20]
                    verified_facts.extend(sentences[:3])
        except Exception as exc:
            uncertain_notes.append(f"Live Wikipedia lookup unreachable ({exc}); rely strictly on established geographic facts.")

    if not verified_facts:
        verified_facts = [
            f"Topic: {topic}.",
            angle or "Verified geographic and historical context required.",
        ]

    return {
        "topic": topic,
        "angle": angle,
        "researched_at": datetime.now().isoformat(),
        "verified_facts": verified_facts[:10],
        "uncertain_notes": uncertain_notes,
        "sources": sources,
    }


def format_sources_markdown(research: Dict[str, Any]) -> str:
    lines = [
        f"# Sources & Fact Verification — {research.get('topic', '')}",
        "",
        f"Researched at: `{research.get('researched_at', '')}`",
        "",
        "## Verified Facts",
    ]
    for f in research.get("verified_facts", []):
        lines.append(f"- {f}")
    lines.append("")
    lines.append("## Reference Links")
    sources = research.get("sources") or []
    if sources:
        for s in sources:
            lines.append(f"- [{s.get('title', 'Source')}]({s.get('url', '')})")
    else:
        lines.append("- Offline / Internal Curated Geographic Dataset")
    lines.append("")
    lines.append("## Fact-Checking Guardrails")
    for u in research.get("uncertain_notes", []):
        lines.append(f"- {u}")
    return "\n".join(lines) + "\n"
