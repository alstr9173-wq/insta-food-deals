"""배경 음식 사진 고르기.
1순위: photos/<분류>/ 폴더에 넣어둔 직접 찍은 사진 (AI 느낌이 제일 적고 저작권 걱정 없음)
2순위: Pexels 무료 사진 (상업적 이용 가능, 출처 표기 의무 없음) - PEXELS_API_KEY 필요
브랜드 공식 이벤트 이미지는 저작권 문제가 있어서 자동으로 가져오지 않는다."""
import os
import random
from pathlib import Path

import requests

PHOTO_DIR = Path(__file__).resolve().parent.parent / "photos"
EXTS = {".jpg", ".jpeg", ".png", ".webp"}

FALLBACK_QUERY = {
    "chicken": "fried chicken", "pizza": "pizza", "burger": "burger", "coffee": "coffee latte",
    "bakery": "bakery bread", "dessert": "dessert cake", "convenience_store": "snacks",
    "korean_food": "korean food", "snack": "snacks", "noodles": "noodles", "other": "food",
}


def pick(category: str, query: str, used_ids: set[str]) -> dict | None:
    """{'id', 'bytes', 'mime', 'credit'} 또는 사진을 못 찾으면 None."""
    return _local(category, used_ids) or _pexels(query, category, used_ids)


def _local(category: str, used_ids: set[str]) -> dict | None:
    folder = PHOTO_DIR / category
    if not folder.is_dir():
        return None
    files = [f for f in folder.iterdir() if f.suffix.lower() in EXTS]
    fresh = [f for f in files if f"local:{category}/{f.name}" not in used_ids] or files
    if not fresh:
        return None
    f = random.choice(fresh)
    mime = "image/png" if f.suffix.lower() == ".png" else "image/webp" if f.suffix.lower() == ".webp" else "image/jpeg"
    return {"id": f"local:{category}/{f.name}", "bytes": f.read_bytes(), "mime": mime, "credit": "직접 촬영"}


def _pexels(query: str, category: str, used_ids: set[str]) -> dict | None:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        print("PEXELS_API_KEY가 없어서 사진 없이 기본 배경으로 만들어요.")
        return None
    for q in [query, FALLBACK_QUERY.get(category, "food")]:
        r = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": key},
            params={"query": q, "orientation": "portrait", "per_page": 30},
            timeout=30,
        )
        if r.status_code != 200:
            print(f"Pexels 검색 실패 ({r.status_code})")
            continue
        photos = [p for p in r.json().get("photos", []) if f"pexels:{p['id']}" not in used_ids]
        if not photos:
            continue
        p = random.choice(photos[:15])
        img = requests.get(p["src"]["large2x"], timeout=60)
        img.raise_for_status()
        return {
            "id": f"pexels:{p['id']}",
            "bytes": img.content,
            "mime": "image/jpeg",
            "credit": f"Photo by {p.get('photographer', '')} on Pexels",
        }
    return None
