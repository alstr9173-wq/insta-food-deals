"""Instagram 공식 API(Instagram 로그인 방식, graph.instagram.com)로 게시한다.
순서: 남은 게시 횟수 확인 → 이미지마다 컨테이너 생성 → (2장 이상이면) 캐러셀 컨테이너 → 처리 완료 대기 → 게시"""
import os
import time

import requests

from .config import GRAPH_HOST, GRAPH_VERSION

BASE = f"{GRAPH_HOST}/{GRAPH_VERSION}"


class GraphError(RuntimeError):
    pass


def _creds() -> tuple[str, str]:
    token = os.environ.get("INSTAGRAM_TOKEN")
    user_id = os.environ.get("INSTAGRAM_USER_ID")
    if not token or not user_id:
        raise SystemExit("INSTAGRAM_TOKEN, INSTAGRAM_USER_ID 환경변수가 필요해요.")
    return token, user_id


def _call(method: str, path: str, token: str, **params) -> dict:
    # 토큰은 본문/파라미터로만 보내고, 오류 메시지에 URL(토큰 포함)을 찍지 않는다.
    if method == "GET":
        r = requests.get(f"{BASE}/{path}", params={**params, "access_token": token}, timeout=60)
    else:
        r = requests.post(f"{BASE}/{path}", data={**params, "access_token": token}, timeout=60)
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code != 200 or "error" in body:
        err = body.get("error", {})
        raise GraphError(f"{method} {path.split('/')[-1]} 실패 ({r.status_code}): {err.get('message', r.text[:200])}")
    return body


def quota_left(token: str, user_id: str) -> int | None:
    """24시간 기준 남은 게시 횟수. 조회가 안 되면 None."""
    try:
        data = _call("GET", f"{user_id}/content_publishing_limit", token, fields="quota_usage,config")
    except GraphError as e:
        print(f"게시 한도 조회 실패, 계속 진행: {e}")
        return None
    item = (data.get("data") or [{}])[0]
    total = (item.get("config") or {}).get("quota_total")
    used = item.get("quota_usage", 0)
    return None if total is None else total - used


def wait_public(urls: list[str], timeout: int = 120) -> None:
    """Instagram이 가져가기 전에 이미지 URL이 실제로 열리는지 확인."""
    deadline = time.time() + timeout
    for url in urls:
        while True:
            r = requests.head(url, timeout=20, allow_redirects=True)
            if r.status_code == 200 and "image" in r.headers.get("content-type", ""):
                break
            if time.time() > deadline:
                raise RuntimeError(f"이미지 URL이 열리지 않아요 ({r.status_code}): {url}")
            time.sleep(5)


def _wait_finished(container_id: str, token: str) -> None:
    for _ in range(30):  # 최대 약 5분
        status = _call("GET", container_id, token, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise GraphError(f"컨테이너 처리 실패: {status}")
        time.sleep(10)
    raise GraphError("컨테이너 처리가 5분 안에 끝나지 않았어요")


def publish(image_urls: list[str], caption: str, alt_text: str = "") -> str:
    token, user_id = _creds()

    left = quota_left(token, user_id)
    if left is not None:
        print(f"남은 게시 횟수(24시간): {left}")
        if left <= 0:
            raise RuntimeError("24시간 게시 한도를 다 썼어요. 다음 시간대에 다시 시도해요.")

    wait_public(image_urls)

    if len(image_urls) == 1:
        params = {"image_url": image_urls[0], "caption": caption}
        if alt_text:
            params["alt_text"] = alt_text
        creation_id = _call("POST", f"{user_id}/media", token, **params)["id"]
    else:
        children = []
        for url in image_urls:
            cid = _call("POST", f"{user_id}/media", token, image_url=url, is_carousel_item="true")["id"]
            _wait_finished(cid, token)
            children.append(cid)
        creation_id = _call(
            "POST", f"{user_id}/media", token,
            media_type="CAROUSEL", children=",".join(children), caption=caption,
        )["id"]

    _wait_finished(creation_id, token)
    media_id = _call("POST", f"{user_id}/media_publish", token, creation_id=creation_id)["id"]
    print(f"게시 완료: media id {media_id}")
    return media_id
