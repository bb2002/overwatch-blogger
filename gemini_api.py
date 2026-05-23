"""Gemini 2.5 Flash Image (Nano Banana) REST 호출: prompt → PNG bytes."""

import base64
import json
import requests

MODEL = "gemini-2.5-flash-image"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
TIMEOUT = 120


def generate_image(prompt: str, api_key: str) -> bytes:
    """영문 prompt → PNG bytes. 실패 시 ValueError/HTTPError."""
    resp = requests.post(
        f"{API_URL}?key={api_key}",
        headers={"content-type": "application/json"},
        data=json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
        }, ensure_ascii=False).encode("utf-8"),
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    candidates = data.get("candidates", [])
    for cand in candidates:
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"])

    raise ValueError(f"Gemini 응답에 inlineData 없음: {json.dumps(data)[:500]}")


if __name__ == "__main__":
    import sys, os
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            with open("secrets.local.json") as f:
                api_key = json.load(f).get("gemini_api_key")
        except FileNotFoundError:
            pass
    if not api_key:
        print("GEMINI_API_KEY 환경변수 또는 secrets.local.json의 gemini_api_key 필요", file=sys.stderr)
        sys.exit(1)

    prompt = sys.argv[1] if len(sys.argv) > 1 else (
        "Overwatch hero Tracer in cinematic action pose, dynamic lighting, "
        "vibrant colors, digital painting, no text"
    )
    png = generate_image(prompt, api_key)
    out = "gemini_test.png"
    with open(out, "wb") as f:
        f.write(png)
    print(f"saved {len(png)} bytes -> {out}")
