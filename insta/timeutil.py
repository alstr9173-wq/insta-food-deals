from datetime import datetime
from zoneinfo import ZoneInfo

from .config import SLOTS

KST = ZoneInfo("Asia/Seoul")
WEEKDAYS = "월화수목금토일"


def now_kst() -> datetime:
    return datetime.now(KST)


def resolve_slot(arg: str) -> int:
    """'auto'면 지금 한국 시간과 가장 가까운 게시 시각을 고른다 (GitHub 예약 실행이 몇 분 늦어도 맞게)."""
    if arg != "auto":
        slot = int(arg)
        if slot not in SLOTS:
            raise SystemExit(f"슬롯은 {sorted(SLOTS)} 중 하나여야 해요: {arg}")
        return slot
    now = now_kst()
    minutes = now.hour * 60 + now.minute

    def distance(h: int) -> int:
        d = abs(minutes - h * 60)
        return min(d, 24 * 60 - d)

    return min(SLOTS, key=distance)


def today_label() -> str:
    n = now_kst()
    return f"{n.year}년 {n.month}월 {n.day}일 ({WEEKDAYS[n.weekday()]})"
