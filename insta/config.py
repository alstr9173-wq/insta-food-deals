"""설정. 게시 시간·주제를 바꾸려면 이 파일만 고치면 된다."""
import os

MODEL = "claude-opus-5-5"
EFFORT = os.environ.get("CLAUDE_EFFORT", "medium")  # low | medium | high

GRAPH_HOST = "https://graph.instagram.com"
GRAPH_VERSION = os.environ.get("GRAPH_API_VERSION", "v27.0")

# 카드 하단 워터마크에 들어갈 계정명 (@ 없이)
ACCOUNT_HANDLE = (os.environ.get("ACCOUNT_HANDLE") or "your_account").lstrip("@")

# 브랜드 공식 이벤트 페이지의 대표 이미지를 3번째 장으로 붙일지 (출처 표기). 끄려면 저장소 Variables에 OFFICIAL_IMAGE=false
USE_OFFICIAL_IMAGE = os.environ.get("OFFICIAL_IMAGE", "true").lower() != "false"

MAX_HASHTAGS = 5
HISTORY_DAYS = 14  # 최근 며칠 안에 올린 이벤트는 다시 올리지 않음

# 음식 사진 분류. photos/<분류>/ 폴더에 직접 찍은 사진을 넣으면 그걸 먼저 쓴다.
PHOTO_CATEGORIES = [
    "chicken", "pizza", "burger", "coffee", "bakery", "dessert",
    "convenience_store", "korean_food", "snack", "noodles", "other",
]

# 한국 시간 기준 게시 시각 → 그 시간대에 찾을 이벤트 주제
SLOTS = {
    8: {
        "name": "아침",
        "theme": (
            "출근·등굣길 아침: 커피·카페 프랜차이즈(스타벅스, 메가커피, 컴포즈커피, 빽다방, 이디야, 투썸 등), "
            "베이커리(파리바게뜨, 뚜레쥬르 등), 편의점 아침 메뉴의 할인·1+1·무료 증정·쿠폰 이벤트"
        ),
    },
    12: {
        "name": "점심",
        "theme": (
            "점심: 버거(맥도날드, 버거킹, 롯데리아, 맘스터치, KFC 등), 분식·김밥, 도시락, 샐러드, "
            "국밥·한식 프랜차이즈의 할인·세트 이벤트·쿠폰"
        ),
    },
    18: {
        "name": "저녁",
        "theme": (
            "저녁 외식·배달: 치킨(교촌, BBQ, bhc, 굽네, 멕시카나, 처갓집 등), 피자(도미노, 파파존스, 피자헛 등), "
            "족발·보쌈 프랜차이즈 할인 이벤트, 배달앱(배달의민족, 쿠팡이츠, 요기요)의 브랜드 할인 쿠폰"
        ),
    },
    22: {
        "name": "야식",
        "theme": (
            "야식·간식: 편의점(CU, GS25, 세븐일레븐, 이마트24) 신상·1+1·2+1 행사, 요즘 SNS에서 유행하는 "
            "음식·디저트 출시 소식, 야식 프랜차이즈 할인 이벤트"
        ),
    },
}
