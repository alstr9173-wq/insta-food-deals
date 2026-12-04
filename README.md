# 인스타 음식 할인정보 자동 게시

매일 한국 시간 **8시 · 12시 · 18시 · 22시**에 GitHub Actions가 자동으로 돌아요.

```
이벤트 웹 검색 (Claude) → 하나 골라 문구 작성 → 음식 사진 고르기 → 카드 2장 생성 → 인스타 게시
```

- 1장: 음식 사진 + 큰 제목 (브랜드 / 혜택)
- 2장: 흐린 사진 위에 손글씨 메모지 (기간, 혜택, 조건, 주의사항)
- 3장: 브랜드 공식 이벤트 페이지의 대표 이미지 + 출처 (못 가져오면 2장만 게시. 끄려면 Variables에 `OFFICIAL_IMAGE` = `false`)
- 캡션: 🗓️ 기간 / 🎁 혜택 / ✔️ 조건 / ⚠️ 주의 / 🔔 팔로우 + 해시태그 5개 이하
- 같은 이벤트·같은 사진은 14일 안에 다시 안 올림 (`data/history.json`)
- 확실한 이벤트를 못 찾으면 그 시간대는 그냥 건너뜀

## 파일 구조

| 파일 | 하는 일 |
|---|---|
| `insta/config.py` | 시간대별 주제, 모델, 해시태그 개수 등 설정 |
| `insta/research.py` | 웹 검색으로 이벤트 찾기 + 문구 작성 |
| `insta/photos.py` | 배경 사진 고르기 (`photos/` 폴더 → Pexels 순서) |
| `templates/cards.html` | 카드 디자인. 브라우저로 열면 예시로 미리보기 |
| `insta/render.py` | 카드를 1080×1350 JPEG로 찍기 |
| `insta/publish.py` | 인스타 공식 API로 게시 |
| `.github/workflows/post.yml` | 하루 4번 예약 실행 |
| `.github/workflows/refresh-token.yml` | 매주 인스타 토큰 자동 갱신 |

## 처음 설정 (한 번만)

### 1. 필요한 계정과 키

| 이름 | 어디서 | 비고 |
|---|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com → API Keys | 검색·문구 작성용 (유료) |
| `PEXELS_API_KEY` | pexels.com/api | 무료. 음식 배경 사진 |
| `INSTAGRAM_TOKEN` | Meta 개발자 앱 (아래 2번) | 장기 토큰 (60일) |
| `INSTAGRAM_USER_ID` | Meta 개발자 앱 (아래 2번) | 숫자 ID |
| `GH_PAT` | GitHub → Settings → Developer settings → Fine-grained tokens | 이 저장소의 **Secrets: Read and write** 권한만. 토큰 자동 갱신용 |

### 2. 인스타 쪽 준비

1. 인스타 앱에서 계정을 **프로페셔널 계정**(크리에이터 또는 비즈니스)으로 전환
2. developers.facebook.com → 앱 만들기 → 사용 사례에서 **Instagram API** 선택
3. **Instagram 로그인을 통한 API 설정** → 인스타 계정 추가 → **토큰 생성**
   - 권한: `instagram_business_basic`, `instagram_business_content_publish`
   - 화면에 나오는 토큰이 `INSTAGRAM_TOKEN`, 계정 ID가 `INSTAGRAM_USER_ID`
4. 토큰은 채팅이나 코드에 붙여넣지 말고 아래 GitHub Secrets에만 넣기

### 3. GitHub 저장소

1. 새 저장소를 **Public**으로 만들기
   - 인스타 API가 이미지를 공개 URL로 가져가서 공개 저장소가 필요해요. 키는 Secrets에 들어가서 남에게 안 보여요.
2. 이 폴더 전체 업로드 (`.github` 폴더 포함, `.env`는 올리지 않기)
3. Settings → Secrets and variables → Actions
   - **Secrets**: 위 표의 5개
   - **Variables**: `ACCOUNT_HANDLE` = 인스타 아이디 (@ 없이)
4. Settings → Actions → General → Workflow permissions → **Read and write** 선택

### 4. 테스트 순서

1. **카드만 확인**: Actions → 인스타 자동 게시 → Run workflow → `sample` 체크 → 실행
   → 끝나면 실행 화면 아래 Artifacts에서 이미지 내려받기
2. **실제 검색 확인 (게시 안 함)**: `sample` 체크 해제하고 실행
   → `caption.txt`, `research_notes.md`로 이벤트가 정확한지 확인. 며칠 돌려보기
3. **실제 게시 켜기**: Variables에 `DRY_RUN` = `false` 추가

끄고 싶으면 `DRY_RUN`을 `true`로 바꾸거나 Actions에서 워크플로를 Disable 하면 돼요.

## 바꾸고 싶을 때

- 시간대별 주제·브랜드: `insta/config.py`의 `SLOTS`
- 게시 시각: `.github/workflows/post.yml`의 `cron` (UTC 기준이라 한국 시간 - 9시간) + `config.py`의 `SLOTS` 키
- 말투·금지어: `insta/research.py`의 `COMPOSE_SYSTEM`
- 카드 디자인: `templates/cards.html` (브라우저로 열어서 바로 확인 가능)
- 직접 찍은 사진 쓰기: `photos/README.md` 참고

## 로컬에서 돌려보기 (선택)

Python 3.12를 설치한 뒤:

```powershell
pip install -r requirements.txt
python -m playwright install chromium
copy .env.example .env   # 값 채우기
python main.py generate --sample
```

결과는 `output/` 폴더에 생겨요. 로컬에서는 게시하지 않아요.

## 주의

- 이벤트 정보가 틀리면 신뢰를 잃으니, 처음 며칠은 dry-run으로 출처(`research_notes.md`)를 꼭 확인하세요.
- 배경 사진은 직접 찍은 것 또는 Pexels 무료 사진만 써요. 브랜드 공식 이벤트 이미지는 3장에 출처와 함께 소개용으로만 넣어요.
  저작권은 브랜드에 있어서, 브랜드가 내려달라고 하면 바로 지우고 `OFFICIAL_IMAGE=false`로 끄세요.
- 비용: Claude 검색·작성 비용이 실행마다 나와요 (하루 4번). 며칠 돌린 뒤 console.anthropic.com에서 실제 금액을 확인하세요.
  줄이려면 `config.py`의 `MODEL`을 `claude-sonnet-5-5`로 바꾸면 됩니다.
