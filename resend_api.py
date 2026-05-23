"""Resend REST: 진행상황 이메일 발송."""

import json
import requests

API_URL = "https://api.resend.com/emails"
DEFAULT_FROM = "onboarding@resend.dev"
TIMEOUT = 15


def send_email(api_key: str, to: str, subject: str, html: str, from_addr: str = DEFAULT_FROM) -> dict:
    r = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps(
            {"from": from_addr, "to": [to], "subject": subject, "html": html},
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
    api_key = secrets.get("resend_api_key")
    if not api_key:
        print("secrets.local.json의 resend_api_key 필요", file=sys.stderr)
        sys.exit(1)

    to = sys.argv[1] if len(sys.argv) > 1 else "ballbot@alignnetworks.io"
    result = send_email(
        api_key=api_key,
        to=to,
        subject="[ballbot-overwatch] 테스트 메일",
        html="<h2>안녕</h2><p>이게 도착했으면 Resend 통합 OK.</p>",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
