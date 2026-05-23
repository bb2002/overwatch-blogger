# PROGRESS — ballbot-overwatch

마지막 업데이트: 2026-05-24

## 현재 위치
**구현 완료 (task 1-24) + 이미지/포맷팅 강화 완료. 핵심 architecture 모두 동작. 남은 건 polish + 발표 준비 (task 25-28) — 발표 직전에 처리.**

## 이미지/포맷팅 강화 (2026-05-24)
- **Gemini 2.5 Flash Image (Nano Banana)** REST로 hero 이미지 생성 → S3 (`ballbot-overwatch-demo/images/`) 업로드 → 본문 첫 `</h2>` 뒤에 inject
- Claude 시스템 프롬프트에 **bold/h3/u/blockquote 강제** + 마지막 줄에 `IMAGE_PROMPT: <영문>` 마커. `generate_post` 반환은 `(html, image_prompt)` tuple
- 이미지 생성 실패해도 본문 흐름은 유지 (safe wrapper)
- 새 모듈: `gemini_api.py` (REST POST), `s3_upload.py` (boto3 put_object)
- 새 secret: `gemini-api-key` (ARN suffix `-FJPdpW`)
- worker role 추가 권한: `s3:PutObject` on `ballbot-overwatch-demo/images/*` (inline policy `s3-images-write`), secrets 읽기 ARN 목록에 gemini 추가
- **Gemini 함정**: 이미지 모델은 free tier에서 limit=0 (paid only). billing 활성화된 GCP project로 AI Studio에서 키 발급해야 paid tier로 인식됨

**S3 사이트 URL (프론트엔드):** http://ballbot-overwatch-demo.s3-website.ap-northeast-2.amazonaws.com/
**Blogger:** https://ballbotoverwatch.blogspot.com/ (현재 글 5편)
**API Lambda Function URL:** https://i5qkirkz3bmylwgbfktn64nzey0zcojn.lambda-url.ap-northeast-2.on.aws/
**Worker Lambda Function URL (콘솔에서 추가, 사용자 결정으로 그대로 둠):** https://ceaalci562d7s3rujchtj5qfkm0gbuyb.lambda-url.ap-northeast-2.on.aws/

## 다음 세션 진입 가이드

1. 이 파일과 `CLAUDE.md` 읽기
2. 발표 직전이라면 task 27 (데모 시나리오 연습) 부터: 위 S3 URL 열어 폼 제출 → 메일 4통 + 글 1편 확인
3. polish 시간이 있다면: task 25 (실패 케이스 점검) → task 26 (메일 문구 통일) → task 28 (스크린샷)
4. AWS 작업이 필요할 땐 `aws login` 먼저 (root account 643468074151, region ap-northeast-2)

함수 이름 확정: Lambda#1 = `overwatch-api`, Lambda#2 = `overwatch-worker`

**API Lambda Function URL:** `https://i5qkirkz3bmylwgbfktn64nzey0zcojn.lambda-url.ap-northeast-2.on.aws/`

**SCP 함정 메모 (2026-05-21):** 본 계정은 Organization member (master: `aws_9@etechcloud.net`), SCP 활성. SCP가 `lambda:InvokeFunctionUrl`을 차단하므로 CLI `add-permission` 1개 statement만으로는 Function URL이 403. **해결**: 콘솔에서 Function URL 활성화하면 AWS가 두 번째 statement (`lambda:InvokeFunction` + `InvokedViaFunctionUrl=true`)도 자동 추가 → SCP 통과. CLI로는 이 통과 statement를 직접 만들 옵션이 없음.

다음에 세션 들어오면:
1. 이 파일 + `CLAUDE.md` 읽기
2. 아래 체크박스 보고 다음 미체크 task부터 진행
3. Design doc은 `~/.gstack/projects/ballbot-overwatch/ballbot-unknown-design-20260519-143433.md`

---

## Task 체크리스트 (총 28개)

### Setup (외부 계정 + AWS 기본 셋업)
- [x] 1. AWS region = `ap-northeast-2` 고정 (확인됨, AWS CLI 설정 완료)
- [x] 2. Resend 가입 → API key 발급 완료 (테스트 메일 미실시, 나중에 task 14에서 통합 검증)
  - https://resend.com/signup
  - Sending access permission으로 key 생성
  - 발급된 `re_xxx` 키 안전한 곳에 보관 (한 번만 보임)
  - 테스트: `curl -X POST 'https://api.resend.com/emails' -H "Authorization: Bearer re_..." -H 'Content-Type: application/json' -d '{"from":"onboarding@resend.dev","to":"본인이메일","subject":"test","html":"<p>working</p>"}'`
- [x] 3. Blogger API v3 활성화 (GCP project: book-and-quill)
- [x] 4. OAuth 데스크톱 앱 client 생성 → refresh token 발급 + blog_id 확보 (id=7393611497489275508, 볼봇의 자동화된 블로그)
- [x] 5. refresh token으로 access token 교환 동작 확인 (scope=blogger, expires_in=3599)

### Parsers (로컬에서 입력 자료 가져오기)
- [x] 6. Python venv + `pip install requests beautifulsoup4` (Python 3.13.7, requests 2.34.2, bs4 4.14.3)
- [x] 7. 뉴스 파서 (`news_parser.py`, `fetch_news(url) -> dict`): title/author/date/body, UA 헤더
- [x] 8. 통계 파서 (`stats_parser.py`, `fetch_stats() -> dict`): 영웅별 role/win/pick/ban rate
- [x] 9. 두 파서 로컬 동작 확인 (뉴스 5243자, 통계 51영웅 모두 필드 채워짐)

### External APIs (외부 호출 모두 `requests`)
- [x] 10. Claude API 호출 함수 (`claude_api.py`, 모델 `claude-opus-4-7`, 시스템 프롬프트로 HTML 본문만 강제)
- [x] 11. 결과 글 품질 확인 — Opus 첫 시도부터 분석 품질 우수, 프롬프트 튜닝 불필요
- [x] 12. Blogger 투고 함수 (`blogger_api.py`, refresh→access 교환 + h2 분리 → 글 투고)
- [x] 13. 로컬 테스트 글 1편 실제 투고 — https://ballbotoverwatch.blogspot.com/2026/05/2.html
- [x] 14. Resend 호출 함수 (`resend_api.py`) + 본인 Resend 계정 이메일(`taxpackcmi@gmail.com`)로 테스트 메일 발송 확인 (도메인 미검증 → from은 `onboarding@resend.dev`, to는 Resend 계정 이메일만)

### IAM + Secrets (AWS 쪽 자격증명)
- [x] 15. Secrets Manager 시크릿 3개 등록 완료 (ap-northeast-2):
  - `claude-api-key` → `arn:...:secret:claude-api-key-dcl4Ct`
  - `blogger-oauth` → `arn:...:secret:blogger-oauth-qd5JLs`
  - `resend-api-key` → `arn:...:secret:resend-api-key-NGmNkR`
- [x] 16. Lambda 실행 역할 2개 생성 완료:
  - `overwatch-api-role`: AWSLambdaBasicExecutionRole + `lambda:InvokeFunction` (`arn:...:function:overwatch-worker`)
  - `overwatch-worker-role`: AWSLambdaBasicExecutionRole + `secretsmanager:GetSecretValue` (시크릿 3개 ARN 한정)

### Worker Lambda (Lambda#2)
- [ ] 17. Lambda#2 (worker) 코드 작성:
  - 시크릿 모듈 전역 lazy-init
  - 최상위 try/except 래퍼 + 실패 시 단계 메일
  - 진입 직후 "처리 시작" → 파싱 → 통계 → "자료 수집 완료" → Claude → "글 생성 완료" → Blogger → "투고 완료+URL"
  - Blogger 응답의 `url` 필드를 메일 4에 포함
  - Resend 호출은 별도 try/except (실패 시 CloudWatch ERROR만)
- [ ] 18. 의존성 zip 패키징:
  - `pip install --platform manylinux2014_x86_64 --only-binary=:all: -t ./package requests beautifulsoup4`
  - 또는 Docker `public.ecr.aws/sam/build-python3.12`
- [ ] 19. Lambda#2 배포 + 설정:
  - Memory 512MB, Timeout 600초
  - 비동기 호출: Max retry attempts = 0, Max event age = 60s
  - 콘솔 테스트 이벤트로 1회 끝까지 동작 확인 (메일 4통 받기)
  - **Lambda 실환경에서 Blizzard 통계 페이지 fetch 200 확인** (AWS IP 차단 시 캐시 HTML 폴백)

### API Lambda + Web (Lambda#1 + S3)
- [ ] 20. Lambda#1 (API) 작성:
  - 입력 검증 (URL/이메일 형식)
  - `boto3.client('lambda').invoke(FunctionName=<Lambda#2>, InvocationType='Event', Payload=json.dumps({...}, ensure_ascii=False).encode('utf-8'))` → StatusCode 202 확인
  - 즉시 `200 OK {"status":"accepted"}` 반환
- [ ] 21. Lambda#1 Function URL 활성화 (Auth type: NONE)
- [ ] 22. CORS 옵션 설정 (콘솔에서만):
  - Allow-Origin = S3 사이트 URL (스킴 포함)
  - Allow-Methods = `POST, OPTIONS`
  - Allow-Headers = `content-type`
- [ ] 23. S3 버킷 + 정적 호스팅 + `index.html`:
  - 폼: 뉴스 URL input, 이메일 input, 안내 문구
  - JS: fetch POST → 응답 받으면 "완료~"

### Integration + Demo
- [x] 24. 전체 흐름 1회 성공 — S3 origin CORS → api 200 → worker async REPORT 정상 → Blogger 글 5편째 추가 (2026-05-21 08:47:52 UTC)
- [ ] 25. 실패 케이스 점검
- [ ] 26. CloudWatch 로그 정리, 메일 문구 통일
- [ ] 27. 데모 시나리오 2회 연습
- [ ] 28. 데모 화면 캡처, 발표 자료

---

## 메모 / 결정 이력

**2026-05-19 office-hours 세션:**
- 처음에 스타트업 모드로 시작 → 과제임을 확인하고 빌더 모드로 전환
- DynamoDB 빼기로 결정 (저장할 상태 없음)
- SES → Resend로 전환 (sandbox 제약 회피)
- Anthropic SDK / google-api-python-client → `requests` REST 직접 호출 (wheel 호환 이슈 회피)
- Day별 일정 → 단일 사이클 task 리스트로 압축
- spec review 1차 (6.5/10, 이슈 19개) → v2 반영
- spec review 2차 (8/10, 이슈 9개) → v3 반영
- v4: Resend 전환 + 단일 사이클 재정리

**2026-05-19 plan-eng-review:**
- 사용자가 full review 스킵 결정 (1주일 솔로 과제에 over-engineering)
- design doc v4 그대로 구현 진행

**2026-05-21 External APIs phase 완료:**
- `news_parser.py` / `stats_parser.py` / `claude_api.py` / `blogger_api.py` / `resend_api.py` / `test_local.py` 작성
- Claude API key 첫 발급분은 워크스페이스 spend limit에 걸려 사용 불가 → 한도 풀린 새 워크스페이스에서 재발급
- Resend 계정 이메일: `taxpackcmi@gmail.com` (도메인 미검증 → 수신은 이 주소만, 데모 시 사용자 입력 시나리오는 이 주소로)
- 전체 로컬 파이프라인 1회 성공 (news→stats→Opus→Blogger 글 실투고 확인)

**2026-05-21 Worker + API Lambda + S3 정적 사이트 + 전체 흐름 완료:**
- `worker.py` / `api.py` 작성 + 의존성 zip 패키징 (manylinux2014_x86_64 wheel)
- 두 Lambda 함수 배포 (overwatch-worker / overwatch-api), 비동기 invoke 설정 (retry 0, event age 60s)
- **SCP 함정**: 조직 SCP가 `lambda:InvokeFunctionUrl`을 차단. CLI `add-permission` 1개 statement만으론 403. 해결책: 콘솔에서 Function URL 활성화하면 AWS가 두 번째 statement (`InvokeFunction` + `InvokedViaFunctionUrl=true`)도 자동 추가 → SCP 통과. 사용자가 콘솔에서 worker URL 만들 때 두 statement가 자동 생성되며 api에도 동일 statement가 들어가서 풀림.
- **검증 사고**: task 19 sync invoke 시 CLI default read timeout(60s) 걸려 자동 retry 3회 → worker 3회 실행 → Blogger 글 3편 추가(총 4편). 비동기 invoke의 MaximumRetryAttempts=0은 sync invoke엔 적용 안 됨. 사용자 결정: 4편 그대로 둠.
- S3 정적 사이트 + index.html (web/index.html, Resend 안내 hint 포함) → http://ballbot-overwatch-demo.s3-website.ap-northeast-2.amazonaws.com/
- CORS Allow-Origin = S3 사이트 URL로 좁힘
- Task 24 검증: 폼 → api(200, 2.7s) → worker async (62.9s) → Blogger 5편째 추가 → 메일 4통

**2026-05-19 setup phase 완료:**
- Resend API key 발급 완료 (사용자 보관, 테스트 메일은 task 14에서 통합 검증)
- GCP project: `book-and-quill` / Blogger API v3 활성화
- OAuth desktop client 생성 + refresh token 발급
- blog: `7393611497489275508` (볼봇의 자동화된 블로그, https://ballbotoverwatch.blogspot.com/)
- `secrets.local.json` 4필드 통합 (client_id/client_secret/refresh_token/blog_id) — task 15에서 그대로 Secrets Manager에 올림
- `.gitignore` 생성 (secrets.local.json, refresh_token.txt, .venv/ 등 제외)
- access token 교환 동작 확인 (scope=blogger, expires_in=3599)

**AWS 설정:**
- region: `ap-northeast-2` (Seoul)
- 자격증명: shared-credentials-file (default 프로파일)

---

## 빠른 참조

| 항목 | 위치 |
|------|------|
| Design doc | `~/.gstack/projects/ballbot-overwatch/ballbot-unknown-design-20260519-143433.md` |
| 프로젝트 폴더 | `/Users/ballbot/Documents/ballbot-overwatch/` |
| 통계 페이지 URL | `https://overwatch.blizzard.com/en-us/rates/?input=PC&map=all-maps&region=Asia&role=All&rq=0&tier=All` |
| 뉴스 페이지 예시 | `https://overwatch.blizzard.com/ko-kr/news/24266875/...` |
| 프론트엔드 (S3) | http://ballbot-overwatch-demo.s3-website.ap-northeast-2.amazonaws.com/ |
| API Function URL | https://i5qkirkz3bmylwgbfktn64nzey0zcojn.lambda-url.ap-northeast-2.on.aws/ |
| Worker Function URL | https://ceaalci562d7s3rujchtj5qfkm0gbuyb.lambda-url.ap-northeast-2.on.aws/ |
| Worker API Gateway URL | https://tw8ffbsx04.execute-api.ap-northeast-2.amazonaws.com/default/overwatch-worker |
| Blogger | https://ballbotoverwatch.blogspot.com/ |
| AWS account / region | 643468074151 / ap-northeast-2 |
| Lambda 함수 | `overwatch-api` (128MB/10s) / `overwatch-worker` (512MB/600s) |
| IAM 역할 | `overwatch-api-role` / `overwatch-worker-role` |
| Secrets | `claude-api-key` / `blogger-oauth` / `resend-api-key` |
| S3 버킷 | `ballbot-overwatch-demo` |

## 코드 구성

| 파일 | 역할 |
|------|------|
| `news_parser.py` | `fetch_news(url) -> dict` (title/author/date/body) |
| `stats_parser.py` | `fetch_stats() -> dict` (51영웅 role/win/pick/ban) |
| `claude_api.py` | `generate_post(news, stats, api_key) -> HTML` (Opus 4.7) |
| `blogger_api.py` | `publish_post(oauth, html) -> dict` (refresh→access→POST) |
| `resend_api.py` | `send_email(api_key, to, subject, html) -> dict` |
| `gemini_api.py` | `generate_image(prompt, api_key) -> PNG bytes` (Nano Banana REST) |
| `s3_upload.py` | `upload_png(bytes, key_hint) -> public URL` (ballbot-overwatch-demo/images/) |
| `worker.py` | Lambda#2 entry, 시크릿 lazy-init, 4단계 메일 + Claude→Gemini→S3→Blogger 흐름 |
| `api.py` | Lambda#1 entry, 입력 검증 + boto3 async invoke worker |
| `test_local.py` | 로컬 통합 테스트 (news→stats→Claude→Gemini→S3→Blogger) |
| `web/index.html` | 프론트엔드 (폼 + fetch POST) |
| `secrets.local.json` | 로컬 시크릿 (`.gitignore`에 등록, 운영은 Secrets Manager) |
