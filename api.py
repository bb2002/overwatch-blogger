"""Lambda#1 (API) entry point.

Function URL로 노출. 입력 검증 후 worker Lambda를 Event(비동기)로 호출하고 즉시 응답.
worker 함수가 4단계 메일을 보내므로 본 함수는 큐 입장 확인만 책임진다.
"""

import base64
import json
import os
import re

import boto3

WORKER_NAME = os.environ.get("WORKER_FUNCTION_NAME", "overwatch-worker")
REGION = os.environ.get("AWS_REGION", "ap-northeast-2")

_lambda_client = None

_URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _client():
    global _lambda_client
    if _lambda_client is None:
        _lambda_client = boto3.client("lambda", region_name=REGION)
    return _lambda_client


def _resp(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _parse_body(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    return json.loads(raw) if raw else {}


def lambda_handler(event, context):
    try:
        data = _parse_body(event)
    except Exception as e:
        return _resp(400, {"error": f"invalid JSON body: {e}"})

    news_url = (data.get("news_url") or "").strip()
    email = (data.get("email") or "").strip()

    if not _URL_RE.match(news_url):
        return _resp(400, {"error": "news_url은 http/https로 시작하는 URL이어야 합니다"})
    if not _EMAIL_RE.match(email):
        return _resp(400, {"error": "올바른 이메일 형식이 아닙니다"})

    payload = json.dumps({"news_url": news_url, "email": email}, ensure_ascii=False).encode("utf-8")

    try:
        r = _client().invoke(
            FunctionName=WORKER_NAME,
            InvocationType="Event",
            Payload=payload,
        )
    except Exception as e:
        return _resp(502, {"error": f"worker invoke 실패: {type(e).__name__}: {e}"})

    status = r.get("StatusCode")
    if status != 202:
        return _resp(502, {"error": f"worker StatusCode={status}"})

    return _resp(200, {
        "status": "accepted",
        "message": "처리를 시작했습니다. 진행 상황은 이메일로 안내됩니다.",
    })
