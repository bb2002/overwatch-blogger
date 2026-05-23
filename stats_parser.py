"""오버워치 공식 rates 페이지에서 영웅별 win/pick/ban rate를 뽑아낸다."""

import re
import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
TIMEOUT = 15
DEFAULT_URL = "https://overwatch.blizzard.com/en-us/rates/?input=PC&map=all-maps&region=Asia&role=All&rq=0&tier=All"

_ROLE_RE = re.compile(r"dark_circle_(\w+)\.svg")


def _pct(cell) -> float | None:
    if cell is None:
        return None
    span = cell.find(class_="percent-value")
    if not span:
        return None
    txt = span.get_text(strip=True).rstrip("%")
    try:
        return float(txt)
    except ValueError:
        return None


def fetch_stats(url: str = DEFAULT_URL) -> dict:
    r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    table = soup.find(class_="herostats-data-table")
    if not table:
        raise ValueError(f"통계 테이블 못 찾음: {url}")

    result = {}
    for hero_cell in table.find_all(class_="hero-cell"):
        name_el = hero_cell.find(class_="hero-name")
        if not name_el:
            continue
        name = name_el.get_text(strip=True)

        role = None
        role_icon = hero_cell.find(class_="hero-role-icon")
        if role_icon and role_icon.get("src"):
            m = _ROLE_RE.search(role_icon["src"])
            if m:
                role = m.group(1)

        wr = hero_cell.find_next_sibling(class_="winrate-cell")
        pr = hero_cell.find_next_sibling(class_="pickrate-cell")
        br = hero_cell.find_next_sibling(class_="banrate-cell")

        result[name] = {
            "role": role,
            "win_rate": _pct(wr),
            "pick_rate": _pct(pr),
            "ban_rate": _pct(br),
        }

    if not result:
        raise ValueError(f"영웅 데이터 0건: {url}")

    return result


if __name__ == "__main__":
    import json
    stats = fetch_stats()
    print(f"[heroes: {len(stats)}]")
    sample = dict(list(stats.items())[:5])
    print(json.dumps(sample, ensure_ascii=False, indent=2))
    print("...")
    # 결측치 확인
    missing = [h for h, v in stats.items() if None in (v["win_rate"], v["pick_rate"], v["ban_rate"], v["role"])]
    if missing:
        print(f"[missing fields: {missing}]")
    else:
        print("[모든 영웅 4필드 채워짐]")
