"""인스타 음식 할인정보 자동 게시.

  python main.py generate [--slot auto|8|12|18|22] [--sample]
      이벤트 검색 → 문구 작성 → 사진 고르기 → 카드 이미지 생성. 결과는 output/ 폴더에 저장 (게시 안 함).
  python main.py publish --base-url https://...
      output/ 의 이미지를 공개 URL로 올려둔 뒤 실행. PUBLISH_ENABLED=true 일 때만 실제로 게시한다.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_dotenv() -> None:
    """로컬 실행용: .env 값을 환경변수로 읽는다 (이미 설정된 값은 덮어쓰지 않음)."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()

from insta import history  # noqa: E402  (.env를 먼저 읽어야 설정이 반영됨)
from insta.config import USE_OFFICIAL_IMAGE  # noqa: E402
from insta.timeutil import now_kst, resolve_slot  # noqa: E402

OUT = ROOT / "output"

# --sample 용 가짜 데이터 (API 키 없이 카드 디자인만 확인할 때). 절대 게시되지 않는다.
SAMPLE_POST = {
    "found": True,
    "skip_reason": "",
    "dedupe_key": "예시치킨|치즈볼 무료",
    "brand": "○○치킨",
    "title_line1": "○○치킨 (예시)",
    "title_line2": "치즈볼 무료 증정",
    "period": "~ 12월 31일",
    "hook": "○○치킨 전 메뉴 주문 시 치즈볼 무료?!",
    "benefit": "○○치킨 앱/웹 주문 시 치즈볼 5알 증정",
    "conditions": ["치킨류 전 메뉴 주문 시 쿠폰 사용 가능", "포장·배달 주문 모두 가능"],
    "warning": "주문할 때 쿠폰 적용 필수",
    "hashtags": ["치킨할인", "치킨이벤트", "오늘뭐먹지"],
    "photo_category": "chicken",
    "photo_query": "fried chicken",
    "source_name": "예시",
    "source_url": "https://example.com",
    "official_page_url": "",
    "official_name": "",
    "alt_text": "튀긴 치킨 사진 위에 이벤트 내용을 적은 카드",
}


def build_caption(post: dict, with_official: bool = False) -> str:
    lines = [post["title_line1"], post["title_line2"], "", f"🗓️ 기간 : {post['period']}", "", post["hook"], ""]
    lines.append(f"🎁 {post['benefit']}")
    lines += [f"✔️ {c}" for c in post["conditions"]]
    if post["warning"]:
        lines.append(f"⚠️ {post['warning']}")
    lines.append("🔔 팔로우하고 할인정보 빠르게 받아보세요")
    lines += ["", f"출처: {post['source_name']}"]
    if with_official:
        lines.append(f"마지막 사진: {post['official_name'] or post['brand']} 공식 이벤트 이미지")
    lines.append("자세한 조건은 매장·앱마다 다를 수 있어요")
    if post["hashtags"]:
        lines += ["", " ".join(f"#{t}" for t in post["hashtags"])]
    return "\n".join(lines)


def cmd_generate(args) -> None:
    from insta import photos
    from insta.render import card_data, render

    slot = resolve_slot(args.slot)
    print(f"시간대: {slot}시 ({now_kst():%Y-%m-%d %H:%M} KST)")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    recent = history.recent()
    if args.sample:
        post, notes = dict(SAMPLE_POST), "(샘플 모드)"
    else:
        from insta.research import find_post

        post, notes = find_post(slot, recent)
    (OUT / "research_notes.md").write_text(notes, encoding="utf-8")

    if not post["found"]:
        print(f"이번 시간대는 건너뛰어요: {post['skip_reason']}")
        (OUT / "skip.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    used_photo_ids = {p.get("photo_id") for p in history.load() if p.get("photo_id")}
    photo = photos.pick(post["photo_category"], post["photo_query"], used_photo_ids)
    official = None
    if USE_OFFICIAL_IMAGE and post.get("official_page_url"):
        from insta import official as official_mod

        official = official_mod.fetch(post["official_page_url"])
    images = render(card_data(post, photo, official), OUT)
    caption = build_caption(post, with_official=official is not None)
    (OUT / "caption.txt").write_text(caption, encoding="utf-8")

    meta = {
        "slot": slot,
        "sample": args.sample,
        "generated_at": now_kst().isoformat(),
        "images": [p.name for p in images],
        "caption": caption,
        "alt_text": post["alt_text"],
        "key": post["dedupe_key"],
        "brand": post["brand"],
        "source_url": post["source_url"],
        "photo_id": photo["id"] if photo else None,
        "photo_credit": photo["credit"] if photo else None,
        "official_image_url": official["url"] if official else None,
        "post": post,
    }
    (OUT / "post.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"이미지 {len(images)}장 생성 완료 → {OUT}")
    print("-" * 40)
    print(caption)


def cmd_publish(args) -> None:
    from insta.publish import publish

    meta_path = OUT / "post.json"
    if not meta_path.exists():
        print("output/post.json이 없어요 (이번 시간대는 건너뛴 것 같아요).")
        return
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    if meta["sample"]:
        sys.exit("샘플 데이터는 게시하지 않아요.")
    if os.environ.get("PUBLISH_ENABLED", "").lower() != "true":
        sys.exit("PUBLISH_ENABLED=true가 아니라서 게시하지 않아요 (dry-run).")

    base = args.base_url.rstrip("/")
    urls = [f"{base}/{name}" for name in meta["images"]]
    media_id = publish(urls, meta["caption"], meta.get("alt_text", ""))

    history.add({
        "key": meta["key"],
        "brand": meta["brand"],
        "slot": meta["slot"],
        "posted_at": now_kst().isoformat(),
        "media_id": media_id,
        "photo_id": meta.get("photo_id"),
        "source_url": meta["source_url"],
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--slot", default="auto")
    g.add_argument("--sample", action="store_true")
    p = sub.add_parser("publish")
    p.add_argument("--base-url", required=True)
    args = parser.parse_args()
    {"generate": cmd_generate, "publish": cmd_publish}[args.cmd](args)


if __name__ == "__main__":
    main()
