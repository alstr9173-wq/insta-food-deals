"""브랜드 공식 이벤트 페이지에서 대표 이미지(og:image, 보통 이벤트 배너)를 가져온다.
화면 캡처는 팝업·쿠키 배너가 같이 찍히는 일이 많아서, 페이지가 공유용으로 지정해둔 이미지를 쓴다."""
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/131.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
# 이 사이트들은 로그인 없이는 이미지를 안 주거나, 브랜드 공식 페이지가 아니다
SKIP_HOSTS = ("instagram.com", "facebook.com", "naver.com", "daum.net", "tistory.com", "youtube.com")
MIN_BYTES = 15_000  # 너무 작은 이미지(로고·아이콘)는 버린다


class _MetaImage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        a = dict(attrs)
        key = (a.get("property") or a.get("name") or "").lower()
        if key in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image") and a.get("content"):
            self.found.setdefault(key, a["content"])


def fetch(page_url: str) -> dict | None:
    """{'bytes', 'mime', 'url'} 또는 못 가져오면 None. 실패해도 게시는 2장으로 계속된다."""
    if not page_url.startswith("https://"):
        return None
    host = urlparse(page_url).hostname or ""
    if any(host == h or host.endswith("." + h) for h in SKIP_HOSTS):
        print(f"공식 이미지 건너뜀 (지원 안 하는 사이트): {host}")
        return None
    try:
        page = requests.get(page_url, headers=HEADERS, timeout=30)
        page.raise_for_status()
        parser = _MetaImage()
        parser.feed(page.text)
        img_url = next((parser.found[k] for k in ("og:image", "og:image:secure_url", "og:image:url", "twitter:image")
                        if k in parser.found), None)
        if not img_url:
            print("공식 페이지에 대표 이미지가 없어요")
            return None
        img_url = urljoin(page.url, unescape(img_url))
        img = requests.get(img_url, headers={**HEADERS, "Referer": page_url}, timeout=60)
        img.raise_for_status()
        mime = img.headers.get("content-type", "").split(";")[0].strip()
        if not mime.startswith("image/") or len(img.content) < MIN_BYTES:
            print(f"공식 이미지가 너무 작거나 이미지가 아니에요 ({mime}, {len(img.content)} bytes)")
            return None
        return {"bytes": img.content, "mime": mime, "url": img_url}
    except requests.RequestException as e:
        print(f"공식 이미지 가져오기 실패: {e.__class__.__name__}")
        return None
