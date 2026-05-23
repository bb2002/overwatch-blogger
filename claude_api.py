"""Claude API 호출: 뉴스+통계 → HTML 블로그 글 + 영문 이미지 프롬프트."""

import json
import re
import requests

API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
MODEL = "claude-opus-4-7"
MAX_TOKENS = 4096
TIMEOUT = 120

IMAGE_PROMPT_MARKER = "IMAGE_PROMPT:"

SYSTEM_PROMPT = f"""당신은 오버워치 메타와 패치 노트를 분석하는 한국어 블로그 작가입니다.

# 출력 형식
- 응답은 **HTML 본문 + 마지막에 이미지 프롬프트 1줄**입니다.
- <html>, <body>, <head> 래퍼 금지.
- 사용 가능한 태그: <h2>, <h3>, <p>, <ul>, <li>, <strong>, <em>, <u>, <blockquote>, <br>.
- 첫 줄은 반드시 <h2> 한국어 제목.

# 시각적 강조 규칙 (지키지 않으면 잘못된 출력)
- 섹션 구분은 <h3>로 (전체 3~4개).
- 핵심 통계 수치/영웅명은 <strong>로 감싸기 (예: <strong>안라 53.5%</strong>).
- 가장 결정적인 결론 문장 1~2개는 <u>로 밑줄.
- 인상 깊은 인용/요점 강조는 <blockquote> 1회 정도 사용.

# 내용 규칙
- 단순 요약 금지 — 패치/뉴스 변화가 통계 흐름과 어떻게 연결되는지 해석.
- 통계 수치는 "%"까지 명시.
- 분량 1500자 내외.
- 광고 문구·이모지·"이 글은 ~"같은 메타 발언 금지.

# 마지막 줄 (필수)
- HTML 마지막 닫는 태그 다음 줄에, 마커 그대로:
  {IMAGE_PROMPT_MARKER} <영문 이미지 프롬프트>
- 프롬프트 예시: "Overwatch hero Tracer in dynamic action pose, cinematic lighting, vibrant colors, digital painting style, 16:9 composition, no text, no UI"
- 글의 주요 영웅 1~2명을 시각적으로 잘 표현하는 한 문장. 50~120자.
- 이미지 안에 글자/UI가 들어가지 않도록 "no text, no UI" 포함.
"""


def generate_post(news: dict, stats: dict, api_key: str) -> tuple[str, str]:
    """뉴스 dict + 통계 dict → (HTML 본문, 영문 image prompt)."""
    user_content = _build_user_prompt(news, stats)

    resp = requests.post(
        API_URL,
        headers={
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        },
        data=json.dumps({
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": user_content}],
        }, ensure_ascii=False).encode("utf-8"),
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    blocks = data.get("content", [])
    text_parts = [b["text"] for b in blocks if b.get("type") == "text"]
    if not text_parts:
        raise ValueError(f"Claude 응답에 text 블록 없음: {data}")
    raw = "".join(text_parts).strip()
    return _split_html_and_image_prompt(raw)


def _split_html_and_image_prompt(raw: str) -> tuple[str, str]:
    """HTML + 마지막 IMAGE_PROMPT 줄 분리. 마커 없으면 빈 prompt 반환."""
    m = re.search(rf"(?m)^\s*{re.escape(IMAGE_PROMPT_MARKER)}\s*(.+?)\s*$", raw)
    if not m:
        return raw.strip(), ""
    image_prompt = m.group(1).strip()
    html = raw[: m.start()].strip()
    return html, image_prompt


def _build_user_prompt(news: dict, stats: dict) -> str:
    stats_lines = []
    for hero, v in stats.items():
        stats_lines.append(
            f"- {hero} ({v.get('role') or '?'}): "
            f"승률 {v['win_rate']}% / 픽률 {v['pick_rate']}% / 밴율 {v['ban_rate']}%"
        )
    stats_block = "\n".join(stats_lines)

    return f"""아래는 오버워치 공식 뉴스 1편과 현재 영웅 통계입니다. 두 자료를 함께 분석해 한국어 HTML 블로그 글을 작성하세요.

# 뉴스
제목: {news['title']}
작성: {news.get('author', '')} / {news.get('date', '')}
원문 URL: {news['url']}

본문:
{news['body']}

# 현재 영웅 통계 (Asia, PC, 전체 티어)
{stats_block}

위 두 자료를 연결지어 분석한 HTML 블로그 본문을 작성하고, **마지막 줄에 영문 이미지 프롬프트**를 시스템 지시대로 붙여 주세요."""


if __name__ == "__main__":
    import sys, os
    api_key = os.environ.get("CLAUDE_API_KEY")
    if not api_key:
        try:
            with open("secrets.local.json") as f:
                api_key = json.load(f).get("claude_api_key")
        except FileNotFoundError:
            pass
    if not api_key:
        print("CLAUDE_API_KEY 환경변수 또는 secrets.local.json의 claude_api_key 필요", file=sys.stderr)
        sys.exit(1)

    from news_parser import fetch_news
    from stats_parser import fetch_stats

    news = fetch_news("https://overwatch.blizzard.com/ko-kr/news/24266875/")
    stats = fetch_stats()
    print(f"[news: {len(news['body'])}자, stats: {len(stats)}영웅]")
    html, image_prompt = generate_post(news, stats, api_key)
    print("---HTML---")
    print(html)
    print(f"\n[HTML length: {len(html)} chars]")
    print(f"\n---IMAGE PROMPT---\n{image_prompt}")
