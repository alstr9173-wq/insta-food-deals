"""이미 올린 이벤트 기록 (data/history.json). 같은 이벤트·같은 사진을 반복하지 않기 위해 쓴다."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from .config import HISTORY_DAYS
from .timeutil import now_kst

PATH = Path(__file__).resolve().parent.parent / "data" / "history.json"


def load() -> list[dict]:
    if not PATH.exists():
        return []
    return json.loads(PATH.read_text(encoding="utf-8")).get("posts", [])


def recent(days: int = HISTORY_DAYS) -> list[dict]:
    cutoff = now_kst() - timedelta(days=days)
    return [p for p in load() if datetime.fromisoformat(p["posted_at"]) >= cutoff]


def add(entry: dict) -> None:
    posts = load()
    posts.append(entry)
    # 오래된 기록은 60일까지만 보관
    cutoff = now_kst() - timedelta(days=60)
    posts = [p for p in posts if datetime.fromisoformat(p["posted_at"]) >= cutoff]
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps({"posts": posts}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
