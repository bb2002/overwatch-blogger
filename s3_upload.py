"""S3에 PNG 업로드 → 공개 HTTPS URL 반환."""

import uuid
import boto3

BUCKET = "ballbot-overwatch-demo"
REGION = "ap-northeast-2"
PREFIX = "images/"

_s3_client = None


def _client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3", region_name=REGION)
    return _s3_client


def upload_png(png_bytes: bytes, key_hint: str = "") -> str:
    """PNG bytes → S3 업로드 → public HTTPS URL.

    버킷은 정적 호스팅 + public-read 정책이 이미 걸려 있어야 한다.
    key_hint는 가독성용 접두사(예: 날짜) — 충돌 방지는 uuid가 담당.
    """
    safe_hint = "".join(c for c in key_hint if c.isalnum() or c in "-_")[:40]
    key = f"{PREFIX}{safe_hint + '-' if safe_hint else ''}{uuid.uuid4().hex}.png"
    _client().put_object(
        Bucket=BUCKET,
        Key=key,
        Body=png_bytes,
        ContentType="image/png",
        CacheControl="public, max-age=31536000, immutable",
    )
    return f"https://{BUCKET}.s3.{REGION}.amazonaws.com/{key}"


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "gemini_test.png"
    with open(path, "rb") as f:
        data = f.read()
    url = upload_png(data, key_hint="test")
    print(url)
