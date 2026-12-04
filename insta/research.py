"""1) 웹 검색으로 지금 진행 중인 프랜차이즈 음식 이벤트 후보를 찾고
2) 그중 하나를 골라 카드·캡션에 들어갈 문구를 JSON으로 받는다."""
import json

import anthropic

from .config import EFFORT, MAX_HASHTAGS, MODEL, PHOTO_CATEGORIES, SLOTS
from .timeutil import today_label

# 모델이 안전 분류로 응답을 거절하면 서버가 다른 모델로 자동 재시도한다.
FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

SEARCH_TOOLS = [
    {
        "type": "web_search_20260209",
        "name": "web_search",
        "max_uses": 8,
        "user_location": {"type": "approximate", "country": "KR", "timezone": "Asia/Seoul"},
    },
    {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 6},
]

RESEARCH_SYSTEM = """너는 한국 인스타그램 할인정보 계정의 리서처다. 대한민국 사람들이 친구에게 공유하고 싶어 할 만한
전국 프랜차이즈 음식 할인·무료 증정·1+1·쿠폰 이벤트, 또는 지금 유행하는 음식 출시 소식을 찾는다.

규칙:
- 오늘 기준으로 진행 중이거나 3일 안에 시작하는 이벤트만. 끝난 이벤트는 제외.
- 근거는 브랜드 공식 홈페이지·공식 앱 공지·공식 SNS·언론 기사여야 한다. 블로그·커뮤니티 글만 있는 건 제외.
- 기간, 대상 메뉴, 참여 방법(앱 쿠폰, 포장/배달 등), 제한 조건을 출처에서 확인한 그대로 적는다. 추측해서 채우지 않는다.
- 특정 지점 한 곳만 하는 행사는 제외. 전국 매장이나 공식 앱에서 되는 것만.
- 혜택이 클수록(무료, 반값, 1+1, 큰 금액 할인), 브랜드가 대중적일수록 우선.

- 가능하면 브랜드 공식 홈페이지의 이벤트 페이지 URL도 찾아 적는다 (이벤트 배너 이미지를 가져올 곳).

결과는 후보 3~6개를 아래 형식으로 정리한다:
[후보 N] 브랜드 / 혜택 한 줄 / 기간 / 대상·참여 방법·조건 / 출처 이름 / 출처 URL / 공식 이벤트 페이지 URL(없으면 없음)"""

COMPOSE_SYSTEM = """너는 한국 인스타그램 할인정보 계정의 에디터다. 리서치 메모에서 이벤트 하나를 골라 게시물 문구를 쓴다.

고르는 기준: 최근에 올린 이벤트와 겹치지 않을 것, 출처가 확실할 것, 공유하고 싶을 만큼 혜택이 클 것.
확실한 후보가 없으면 found=false로 두고 skip_reason에 이유를 쓴다. 억지로 만들지 않는다.

말투 (사람이 쓴 것처럼):
- 짧은 구어체, 명사형 끝맺음("~ 가능", "~ 증정", "~ 필수"). "~입니다", "~하세요!" 같은 딱딱한 안내문 어미는 쓰지 않는다.
- "총정리", "꿀팁 대방출", "놓치지 마세요", "여러분", "역대급" 같은 상투어 금지. 영어 단어 섞지 않기. 대시(—) 금지.
- 느낌표·물음표는 hook에서만 한 번. 과장 금지: 출처에 없는 내용은 쓰지 않는다.

필드 길이 (카드에 들어가니 꼭 지킬 것):
- title_line1: 보통 브랜드명, 10자 이내
- title_line2: 혜택 핵심, 12자 이내 (예: "치필링 무료 증정", "전 메뉴 5천원 할인")
- period: "~ 12월 31일" 또는 "12월 1일 ~ 12월 7일" 형식
- hook: 20~30자 한 줄 (예: "멕시카나 전 메뉴 주문 시 치필링 무료?!")
- benefit: 핵심 혜택 한 줄, 30자 이내
- conditions: 2~3개, 각 25자 이내 (대상 메뉴, 주문 방법, 사용 조건)
- warning: 놓치기 쉬운 조건 하나, 22자 이내. 없으면 빈 문자열
- hashtags: 3~5개, # 없이, 띄어쓰기 없이 (브랜드명, 메뉴명, "치킨할인" 같은 검색어)
- photo_query: 배경 사진 검색용 영어 2~3단어 (예: "fried chicken", "iced latte")
- dedupe_key: "브랜드|혜택" 형태로 짧게
- official_page_url: 이 이벤트를 안내하는 브랜드 공식 페이지 URL (공식 홈페이지 이벤트 페이지, 공식 앱 웹 공지 등).
  언론 기사·블로그·커뮤니티 URL은 넣지 않는다. 리서치 메모에 공식 페이지가 없으면 빈 문자열
- official_name: 그 공식 페이지 이름 (예: "멕시카나 공식 홈페이지"). 없으면 빈 문자열"""

POST_SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "skip_reason": {"type": "string"},
        "dedupe_key": {"type": "string"},
        "brand": {"type": "string"},
        "title_line1": {"type": "string"},
        "title_line2": {"type": "string"},
        "period": {"type": "string"},
        "hook": {"type": "string"},
        "benefit": {"type": "string"},
        "conditions": {"type": "array", "items": {"type": "string"}},
        "warning": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "photo_category": {"type": "string", "enum": PHOTO_CATEGORIES},
        "photo_query": {"type": "string"},
        "source_name": {"type": "string"},
        "source_url": {"type": "string"},
        "official_page_url": {"type": "string"},
        "official_name": {"type": "string"},
        "alt_text": {"type": "string"},
    },
    "required": [
        "found", "skip_reason", "dedupe_key", "brand", "title_line1", "title_line2", "period", "hook",
        "benefit", "conditions", "warning", "hashtags", "photo_category", "photo_query",
        "source_name", "source_url", "official_page_url", "official_name", "alt_text",
    ],
    "additionalProperties": False,
}


def _text(resp) -> str:
    return "\n".join(b.text for b in resp.content if b.type == "text").strip()


def _check(resp, step: str) -> None:
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"{step}: 모델이 응답을 거절했어요 ({resp.stop_details})")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError(f"{step}: 응답이 길이 한도에서 잘렸어요")


def research(client: anthropic.Anthropic, slot: int, recent_posts: list[dict]) -> str:
    recent_lines = "\n".join(f"- {p['key']}" for p in recent_posts) or "- (없음)"
    prompt = (
        f"오늘은 {today_label()}이다. 이번 게시 시간대는 {slot}시({SLOTS[slot]['name']})이고 "
        f"주제는 다음과 같다:\n{SLOTS[slot]['theme']}\n\n"
        f"최근에 이미 올린 이벤트 (다시 찾지 말 것):\n{recent_lines}\n\n"
        "웹 검색으로 후보를 찾아 정리해줘."
    )
    messages = [{"role": "user", "content": prompt}]
    for _ in range(6):
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=RESEARCH_SYSTEM,
            messages=messages,
            tools=SEARCH_TOOLS,
            output_config={"effort": EFFORT},
            **FALLBACK,
        )
        if resp.stop_reason == "pause_turn":  # 서버 쪽 검색이 길어져 잠시 멈춘 경우 이어서 진행
            messages.append({"role": "assistant", "content": resp.content})
            continue
        _check(resp, "리서치")
        return _text(resp)
    raise RuntimeError("리서치가 너무 오래 걸려서 중단했어요")


def compose(client: anthropic.Anthropic, slot: int, notes: str, recent_posts: list[dict]) -> dict:
    recent_lines = "\n".join(f"- {p['key']}" for p in recent_posts) or "- (없음)"
    prompt = (
        f"오늘은 {today_label()}, {slot}시({SLOTS[slot]['name']}) 게시물이다.\n\n"
        f"최근에 올린 이벤트:\n{recent_lines}\n\n"
        f"<research_notes>\n{notes}\n</research_notes>"
    )
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=8000,
        system=COMPOSE_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": POST_SCHEMA}},
        **FALLBACK,
    )
    _check(resp, "문구 작성")
    post = json.loads(_text(resp))
    return _clean(post)


def _clean(post: dict) -> dict:
    post["conditions"] = [c.strip() for c in post["conditions"] if c.strip()][:3]
    tags = []
    for t in post["hashtags"]:
        t = t.strip().lstrip("#").replace(" ", "")
        if t and t not in tags:
            tags.append(t)
    post["hashtags"] = tags[:MAX_HASHTAGS]
    if post["found"] and not post["source_url"].startswith("http"):
        post["found"] = False
        post["skip_reason"] = "출처 URL이 없어요"
    return post


def find_post(slot: int, recent_posts: list[dict]) -> tuple[dict, str]:
    client = anthropic.Anthropic()
    notes = research(client, slot, recent_posts)
    return compose(client, slot, notes, recent_posts), notes
