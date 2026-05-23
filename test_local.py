"""로컬 통합 테스트: news → stats → Claude → Gemini → S3 → Blogger 전체 1회.

사용법: .venv/bin/python test_local.py [news_url]
"""

import datetime
import json
import sys

from news_parser import fetch_news
from stats_parser import fetch_stats
from claude_api import generate_post
from gemini_api import generate_image
from s3_upload import upload_png
from blogger_api import publish_post


def _inject_hero(html: str, url: str) -> str:
    tag = (
        f'<p><img src="{url}" alt="" '
        f'style="max-width:100%;height:auto;border-radius:8px;" /></p>'
    )
    i = html.find("</h2>")
    if i == -1:
        return tag + html
    j = i + len("</h2>")
    return html[:j] + "\n" + tag + html[j:]


def main():
    news_url = sys.argv[1] if len(sys.argv) > 1 else "https://overwatch.blizzard.com/ko-kr/news/24266875/"

    with open("secrets.local.json") as f:
        secrets = json.load(f)
    oauth = {k: secrets[k] for k in ("client_id", "client_secret", "refresh_token", "blog_id")}
    claude_key = secrets["claude_api_key"]
    gemini_key = secrets["gemini_api_key"]

    print(f"[1/6] news fetch: {news_url}")
    news = fetch_news(news_url)
    print(f"      title: {news['title']}")
    print(f"      body: {len(news['body'])} chars")

    print("[2/6] stats fetch")
    stats = fetch_stats()
    print(f"      heroes: {len(stats)}")

    print("[3/6] Claude (Opus) 글 + 이미지 프롬프트 생성")
    html, image_prompt = generate_post(news, stats, claude_key)
    print(f"      HTML: {len(html)} chars")
    print(f"      image prompt: {image_prompt!r}")

    print("[4/6] Gemini 이미지 생성")
    if image_prompt:
        png = generate_image(image_prompt, gemini_key)
        print(f"      PNG: {len(png)} bytes")
        print("[5/6] S3 업로드")
        hint = datetime.datetime.utcnow().strftime("%Y%m%d")
        hero_url = upload_png(png, key_hint=hint)
        print(f"      url: {hero_url}")
        html = _inject_hero(html, hero_url)
        print(f"      HTML w/ image: {len(html)} chars")
    else:
        print("      (이미지 프롬프트 없음 — 스킵)")

    print("[6/6] Blogger 투고")
    result = publish_post(oauth, html)
    print(f"      id: {result['id']}")
    print(f"      title: {result['title']}")
    print(f"      url: {result['url']}")


if __name__ == "__main__":
    main()
