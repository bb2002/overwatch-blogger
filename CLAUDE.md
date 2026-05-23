# ballbot-overwatch

오버워치 뉴스 + 영웅 통계를 Claude로 분석해서 Google Blogger에 자동 투고하는 시스템. 1주일 학교 과제, 솔로, Python.

## 현재 진행상황
**→ `PROGRESS.md` 참조 (체크리스트 + 다음 단계)**

## Design Doc (source of truth)
`~/.gstack/projects/ballbot-overwatch/ballbot-unknown-design-20260519-143433.md`

Status: APPROVED (v4). office-hours로 작성, spec review 2회 거침 (quality 8/10).

## 아키텍처 요약
```
[S3 정적 HTML 폼]
        |
        | POST (뉴스 URL + 이메일)
        v
[Lambda#1 API] -- boto3 invoke (async, Event) --> [Lambda#2 Worker]
        |                                              |
        | 즉시 200 "완료~"                              v
        v                                       1. "처리 시작" 메일
   사용자 화면                                   2. 뉴스 파싱
                                                3. 통계 파싱
                                                4. "자료 수집 완료" 메일
                                                5. Claude API 호출
                                                6. "글 생성 완료" 메일
                                                7. Blogger 투고
                                                8. "투고 완료 + URL" 메일
```

## 핵심 결정 (변경 금지 영역)
- **AWS region:** `ap-northeast-2` (Seoul) 고정
- **이메일:** Resend (AWS SES 사용 안 함)
- **외부 호출 전부 `requests`로 REST 직접:** Anthropic SDK / google-api-python-client 사용 안 함 (pydantic-core 등 wheel 호환 이슈 회피)
- **의존성 최종:** `requests` + `beautifulsoup4` 2개
- **Lambda#2 timeout:** 600초, memory 512MB, max retry attempts 0
- **시크릿은 모듈 전역에서 lazy-init** (handler 밖)
- **Function URL CORS는 콘솔/CLI 설정에서만** (코드에 Access-Control 헤더 박지 말 것)

## 시크릿 (Secrets Manager에 저장 예정)
1. `claude-api-key` (문자열)
2. `blogger-oauth` (JSON: `client_id`, `client_secret`, `refresh_token`, `blog_id`)
3. `resend-api-key` (문자열)

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore
