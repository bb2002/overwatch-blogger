"""Lambda#2 (worker) entry point.

이벤트 페이로드: {"news_url": "...", "email": "..."}
처리 단계마다 Resend 메일 발송. 실패 시 단계 메일 + 예외 raise (재시도는 Lambda 설정에서 0회로 차단).
"""

import datetime
import json
import os
import traceback

import boto3

from news_parser import fetch_news
from stats_parser import fetch_stats
from claude_api import generate_post
from gemini_api import generate_image
from s3_upload import upload_png
from blogger_api import publish_post
from resend_api import send_email

# 모듈 전역 lazy-init: 첫 invocation에서 fetch, warm invocation에서 재사용.
_secret_cache: dict = {}
_secrets_client = None


def _sm_client():
    global _secrets_client
    if _secrets_client is None:
        _secrets_client = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "ap-northeast-2"))
    return _secrets_client


def _get_secret(name: str) -> str:
    if name not in _secret_cache:
        _secret_cache[name] = _sm_client().get_secret_value(SecretId=name)["SecretString"]
    return _secret_cache[name]


def _claude_key() -> str:
    return _get_secret("claude-api-key")


def _gemini_key() -> str:
    return _get_secret("gemini-api-key")


def _blogger_oauth() -> dict:
    return json.loads(_get_secret("blogger-oauth"))


def _resend_key() -> str:
    return _get_secret("resend-api-key")


def _safe_send(to: str, subject: str, html: str) -> None:
    """Resend 호출은 본 흐름과 분리 — 메일 실패가 작업을 멈추지 않게 한다."""
    try:
        send_email(_resend_key(), to=to, subject=subject, html=html)
    except Exception as e:
        print(f"[ERROR] Resend 발송 실패 (subject={subject!r}): {type(e).__name__}: {e}")


def _inject_hero_image(html: str, image_url: str) -> str:
    """HTML 본문 앞쪽(첫 <h2> 바로 뒤)에 hero 이미지를 삽입.
    Blogger 제목은 첫 <h2>를 떼어가므로, 그 다음에 박아야 본문에 노출된다.
    첫 <h2>가 없으면 맨 앞에 박는다.
    """
    img_tag = (
        f'<p><img src="{image_url}" alt="" '
        f'style="max-width:100%;height:auto;border-radius:8px;" /></p>'
    )
    idx = html.find("</h2>")
    if idx == -1:
        return img_tag + html
    insert_at = idx + len("</h2>")
    return html[:insert_at] + "\n" + img_tag + html[insert_at:]


def _maybe_generate_hero(image_prompt: str) -> str | None:
    """이미지 생성 + S3 업로드. 실패해도 본문 흐름은 안 깬다 — None 반환."""
    if not image_prompt:
        print("[WARN] Claude가 이미지 프롬프트를 반환하지 않음 — 이미지 생략")
        return None
    try:
        png = generate_image(image_prompt, _gemini_key())
        date_hint = datetime.datetime.utcnow().strftime("%Y%m%d")
        url = upload_png(png, key_hint=date_hint)
        print(f"[INFO] hero 이미지 업로드: {url} (prompt={image_prompt!r})")
        return url
    except Exception as e:
        print(f"[ERROR] 이미지 생성/업로드 실패 — 이미지 없이 진행: {type(e).__name__}: {e}")
        return None


def lambda_handler(event, context):
    news_url = event.get("news_url")
    user_email = event.get("email")
    if not news_url or not user_email:
        msg = f"event에 news_url/email 누락: {event}"
        print(f"[ERROR] {msg}")
        return {"statusCode": 400, "error": msg}

    try:
        _safe_send(
            user_email,
            "[ballbot-overwatch] 1/4 처리 시작",
            f"<p>요청을 받았습니다. 분석을 시작합니다.</p><p>뉴스: <a href=\"{news_url}\">{news_url}</a></p>",
        )

        news = fetch_news(news_url)
        stats = fetch_stats()
        _safe_send(
            user_email,
            "[ballbot-overwatch] 2/4 자료 수집 완료",
            f"<p>뉴스: <strong>{news['title']}</strong> ({len(news['body'])}자)</p>"
            f"<p>영웅 통계: {len(stats)}명</p><p>Claude로 분석 글을 만드는 중...</p>",
        )

        html, image_prompt = generate_post(news, stats, _claude_key())
        hero_url = _maybe_generate_hero(image_prompt)
        if hero_url:
            html = _inject_hero_image(html, hero_url)

        _safe_send(
            user_email,
            "[ballbot-overwatch] 3/4 글 생성 완료",
            f"<p>분석 글 생성 완료 ({len(html)}자).</p>"
            + (f'<p>대표 이미지 생성됨: <a href="{hero_url}">{hero_url}</a></p>' if hero_url else "<p>(대표 이미지 생성 실패 — 본문은 정상 투고됩니다.)</p>")
            + "<p>Blogger에 투고 중...</p>",
        )

        result = publish_post(_blogger_oauth(), html)
        post_url = result.get("url", "(URL 없음)")
        _safe_send(
            user_email,
            "[ballbot-overwatch] 4/4 투고 완료",
            f"<p>블로그 글 투고 완료!</p>"
            f"<p>제목: <strong>{result.get('title', '')}</strong></p>"
            f"<p>URL: <a href=\"{post_url}\">{post_url}</a></p>",
        )

        return {"statusCode": 200, "url": post_url, "id": result.get("id")}

    except Exception as e:
        tb = traceback.format_exc()
        print(f"[ERROR] worker 처리 실패: {tb}")
        _safe_send(
            user_email,
            "[ballbot-overwatch] 처리 실패",
            f"<p>처리 중 오류가 발생했습니다.</p>"
            f"<p><strong>{type(e).__name__}</strong>: {e}</p>"
            f"<pre style=\"font-size:11px\">{tb}</pre>",
        )
        raise
