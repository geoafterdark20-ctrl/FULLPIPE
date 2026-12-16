"""Step 10: High-CTR Thumbnail Generator, Publishing Assets & YouTube Data API v3 Uploader."""

import json
import os
import re
import textwrap
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont  # type: ignore
except ImportError:
    Image = None  # type: ignore

try:
    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from googleapiclient.discovery import build  # type: ignore
    from googleapiclient.http import MediaFileUpload  # type: ignore
except ImportError:
    Request = None  # type: ignore

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def _clean_yt_title(raw_title: str) -> str:
    """Strips #Shorts and any #hashtags from the title so CTR is not penalized."""
    cleaned = re.sub(r"(?:^|\s)#\w+", "", raw_title or "")
    return " ".join(cleaned.split()).strip()[:75]


def _ensure_desc_hashtags(desc: str, tags: list[str]) -> str:
    base = (desc or "").strip()
    if "#shorts" not in base.lower():
        tag_str = " ".join(f"#{t.replace(' ', '')}" for t in (tags or ["shorts", "geography", "maps", "history"])[:5])
        if "#shorts" not in tag_str.lower():
            tag_str = f"#shorts {tag_str}"
        base = f"{base}\n\n{tag_str}".strip()
    return base


def _load_bold_font(size: int) -> Any:
    if ImageFont is None:
        return None
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_thumbnail(
    hero_frame_path: Path,
    out_thumb_path: Path,
    topic_title: str,
    badge_text: str = "GEOGRAPHY MYSTERY",
) -> Path:
    """Composites a high-contrast 1080x1920 Shorts cover/thumbnail from the hero map frame."""
    out_thumb_path.parent.mkdir(parents=True, exist_ok=True)
    if Image is None:
        if hero_frame_path.exists():
            out_thumb_path.write_bytes(hero_frame_path.read_bytes())
        return out_thumb_path

    if hero_frame_path.exists():
        img = Image.open(hero_frame_path).convert("RGB").resize((1080, 1920))
        img = ImageEnhance.Contrast(img).enhance(1.16)
        img = ImageEnhance.Color(img).enhance(1.18)
    else:
        img = Image.new("RGB", (1080, 1920), (12, 32, 58))

    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for y in range(520):
        alpha = int(215 * (1.0 - y / 520.0))
        draw.rectangle([(0, y), (1080, y + 1)], fill=(4, 10, 24, alpha))
    for y in range(1380, 1920):
        alpha = int(225 * ((y - 1380) / 540.0))
        draw.rectangle([(0, y), (1080, y + 1)], fill=(4, 10, 24, alpha))

    badge_font = _load_bold_font(36)
    draw.rounded_rectangle([(280, 130), (800, 198)], radius=34, fill=(250, 204, 21, 245))
    draw.text((540, 164), badge_text.upper(), fill=(15, 23, 42, 255), font=badge_font, anchor="mm")

    clean_title = _clean_yt_title(topic_title).upper()
    wrapped = textwrap.wrap(clean_title, width=18)[:3]
    title_font = _load_bold_font(86)
    y_cursor = 270
    for idx, line in enumerate(wrapped):
        fill_col = (253, 224, 71, 255) if idx == len(wrapped) - 1 else (255, 255, 255, 255)
        draw.text(
            (540, y_cursor),
            line,
            fill=fill_col,
            font=title_font,
            anchor="ma",
            stroke_width=8,
            stroke_fill=(2, 6, 23, 245),
        )
        y_cursor += 102

    composited = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    composited.save(out_thumb_path, format="PNG", optimize=True)
    return out_thumb_path


def write_publishing_assets(
    ep_dir: Path,
    storyboard: Dict[str, Any],
    research: Dict[str, Any],
    qc_report: Dict[str, Any],
    video_path: Path,
    thumb_path: Path,
    youtube_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Saves structured metadata JSON and a human-ready publish_kit.md in the episode folder."""
    raw_title = storyboard.get("youtube_title") or storyboard.get("topic", "GeoShort")
    title = _clean_yt_title(raw_title)
    tags = storyboard.get("tags") or ["geography", "maps", "history", "shorts"]
    desc = _ensure_desc_hashtags(storyboard.get("youtube_description") or "", tags)
    hashtags = [f"#{t.replace(' ', '')}" for t in tags[:6]]
    summary = " ".join(research.get("verified_facts", [])[:3])

    meta = {
        "episode_id": ep_dir.name,
        "topic": storyboard.get("topic", ""),
        "preset": storyboard.get("preset", "hybrid"),
        "youtube_title": title,
        "youtube_description": desc,
        "tags": tags,
        "hashtags": hashtags,
        "short_summary": summary,
        "video_file": str(video_path),
        "thumbnail_file": str(thumb_path),
        "qc_passed": bool(qc_report.get("passed", False)),
        "youtube_video_id": youtube_id,
        "youtube_url": f"https://youtube.com/shorts/{youtube_id}" if youtube_id else None,
    }
    (ep_dir / "youtube_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    kit_lines = [
        f"# YouTube Publishing Kit — {meta['topic']}",
        "",
        f"**Title:** `{meta['youtube_title']}`",
        f"**Tags:** `{', '.join(tags)}`",
        f"**Hashtags:** `{' '.join(hashtags)}`",
        f"**QC Status:** `{'PASSED' if meta['qc_passed'] else 'FAILED'}`",
        "",
        "## Description",
        desc,
        "",
        "## Short Summary",
        summary,
        "",
        "## Output Files",
        f"- Video: `{video_path.name}`",
        f"- Thumbnail: `{thumb_path.name}`",
        "- Sources: `sources.md`",
    ]
    (ep_dir / "publish_kit.md").write_text("\n".join(kit_lines) + "\n", encoding="utf-8")
    return meta


def get_youtube_service(base_dir: Path, cfg: Dict[str, Any]) -> Any:
    if Request is None:
        raise RuntimeError("Google API client packages not installed. Run: py -m pip install -r requirements.txt")
    yt_cfg = cfg.get("youtube") or {}
    secret_path = base_dir / yt_cfg.get("client_secret_file", "client_secret.json")
    token_path = base_dir / yt_cfg.get("token_file", "youtube_token.json")

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), YOUTUBE_SCOPES)
    elif os.environ.get("YOUTUBE_TOKEN_JSON"):
        creds = Credentials.from_authorized_user_info(json.loads(os.environ["YOUTUBE_TOKEN_JSON"]), YOUTUBE_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            if not secret_path.exists():
                raise FileNotFoundError(f"Missing YouTube OAuth secret: {secret_path}")
            flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), YOUTUBE_SCOPES)
            creds = flow.run_local_server(port=0)
            token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_episode_to_youtube(
    video_path: Path,
    thumb_path: Path,
    storyboard: Dict[str, Any],
    base_dir: Path,
    cfg: Dict[str, Any],
    privacy: str = "private",
    log_fn: Optional[Any] = None,
) -> str:
    yt = get_youtube_service(base_dir, cfg)
    yt_cfg = cfg.get("youtube") or {}
    tags = storyboard.get("tags", ["geography", "maps", "shorts"])
    clean_title = _clean_yt_title(storyboard.get("youtube_title") or storyboard["topic"])
    clean_desc = _ensure_desc_hashtags(storyboard.get("youtube_description", ""), tags)

    body = {
        "snippet": {
            "title": clean_title,
            "description": clean_desc,
            "tags": tags,
            "categoryId": str(yt_cfg.get("category_id", "27")),
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    resp = yt.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    vid_id = resp["id"]
    if thumb_path.exists():
        try:
            yt.thumbnails().set(videoId=vid_id, media_body=MediaFileUpload(str(thumb_path))).execute()
        except Exception:
            pass
    if log_fn:
        log_fn(f"Uploaded to YouTube Shorts: https://youtube.com/shorts/{vid_id}")
    return vid_id
