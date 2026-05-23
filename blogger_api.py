"""Blogger v3 REST: refresh token으로 access token 교환 → 글 투고."""

import json
import requests
from bs4 import BeautifulSoup

TOKEN_URL = "https://oauth2.googleapis.com/token"
POSTS_URL = "https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts"
TIMEOUT = 30


def _exchange_access_token(oauth: dict) -> str:
    r = requests.post(
        TOKEN_URL,
        data={
            "client_id": oauth["client_id"],
            "client_secret": oauth["client_secret"],
            "refresh_token": oauth["refresh_token"],
            "grant_type": "refresh_token",
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def _split_title_and_body(html: str) -> tuple[str, str]:
    """Claude가 첫 줄에 <h2>제목</h2>을 넣어 줌. 그걸 Blogger title로 쓰고 본문에서 제거."""
    soup = BeautifulSoup(html, "html.parser")
    h2 = soup.find("h2")
    if not h2:
        raise ValueError("HTML 첫 줄 <h2> 제목 없음 — Claude 응답 형식 문제")
    title = h2.get_text(strip=True)
    h2.extract()
    body = str(soup).strip()
    return title, body


def publish_post(oauth: dict, html: str) -> dict:
    """html 첫 <h2>를 제목으로, 나머지를 본문으로 Blogger에 투고. Blogger 응답 dict 반환."""
    title, body = _split_title_and_body(html)
    access_token = _exchange_access_token(oauth)

    r = requests.post(
        POSTS_URL.format(blog_id=oauth["blog_id"]),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        data=json.dumps(
            {"kind": "blogger#post", "title": title, "content": body},
            ensure_ascii=False,
        ).encode("utf-8"),
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return r.json()


if __name__ == "__main__":
    import sys
    with open("secrets.local.json") as f:
        secrets = json.load(f)
    oauth = {k: secrets[k] for k in ("client_id", "client_secret", "refresh_token", "blog_id")}

    # 인자로 HTML 파일 받거나, 표준 입력으로 받기
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            html = f.read()
    else:
        html = sys.stdin.read()

    result = publish_post(oauth, html)
    print(json.dumps(
        {k: result.get(k) for k in ("id", "url", "title", "published")},
        ensure_ascii=False, indent=2,
    ))
