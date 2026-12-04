"""templates/cards.html에 데이터를 넣고 Playwright(크롬)로 카드마다 1080x1350 JPEG를 찍는다."""
import base64
import json
import random
from pathlib import Path

from playwright.sync_api import sync_playwright

from .config import ACCOUNT_HANDLE

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "cards.html"

TAPES = ["#F7A8B8", "#A8D8F7", "#FFD97A", "#B8E6B0", "#D3B8F7"]
STICKERS = ["bunny", "cat", "star"]


def _data_uri(img: dict | None) -> str | None:
    if not img:
        return None
    return f"data:{img['mime']};base64,{base64.b64encode(img['bytes']).decode()}"


def card_data(post: dict, photo: dict | None, official: dict | None = None) -> dict:
    """템플릿이 읽는 형태로 변환. 매번 테이프 색·기울기·스티커를 조금씩 바꿔 똑같은 틀처럼 안 보이게 한다."""
    return {
        "render": True,
        "handle": ACCOUNT_HANDLE,
        "photo": _data_uri(photo),
        "official": {"image": _data_uri(official), "source": post["official_name"] or post["brand"]} if official else None,
        "variant": {
            "tape": random.choice(TAPES),
            "tilt": round(random.uniform(-2.0, 2.0), 1),
            "sticker": random.choice(STICKERS),
        },
        "post": {
            "title_line1": post["title_line1"],
            "title_line2": post["title_line2"],
            "period": post["period"],
            "highlight": post["hook"],
            "bullets": [post["benefit"], *post["conditions"]],
            "warning": post["warning"],
        },
    }


def render(data: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__POST_DATA__*/null", payload, 1)

    paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        page.set_content(html, wait_until="networkidle")
        page.evaluate("document.fonts.ready.then(() => true)")
        cards = page.locator(".card")
        for i in range(cards.count()):
            path = out_dir / f"{i + 1:02d}.jpg"
            cards.nth(i).screenshot(path=str(path), type="jpeg", quality=92)
            paths.append(path)
        browser.close()
    return paths
