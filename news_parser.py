"""오버워치 공식 뉴스 페이지에서 제목/본문/메타데이터를 뽑아낸다."""

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
TIMEOUT = 15


def fetch_news(url: str) -> dict:
    r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    title_el = soup.find("h1", class_="blog-title")
    body_el = soup.find(class_="blog-content")
    if not title_el or not body_el:
        raise ValueError(f"본문/제목 셀렉터 매칭 실패: {url}")

    body = body_el.get_text("\n", strip=True)
    if not body:
        raise ValueError(f"본문이 비어 있음: {url}")

    author_el = soup.find(class_="author-name")
    date_el = soup.find(class_="publish-date")

    return {
        "url": url,
        "title": title_el.get_text(strip=True),
        "author": author_el.get_text(strip=True) if author_el else "",
        "date": date_el.get_text(strip=True) if date_el else "",
        "body": body,
    }


if __name__ == "__main__":
    import sys, json
    url = sys.argv[1] if len(sys.argv) > 1 else "https://overwatch.blizzard.com/ko-kr/news/24266875/"
    result = fetch_news(url)
    print(json.dumps({k: (v if k != "body" else v[:300] + "...") for k, v in result.items()},
                     ensure_ascii=False, indent=2))
    print(f"\n[body length: {len(result['body'])} chars]")
