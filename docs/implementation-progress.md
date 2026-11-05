# 구현 진행 기록

## Docker 빌드 컨텍스트 누락 수정 — 2026-11-05

Dockerfile에서 `scripts/smoke_api.py`를 복사하도록 추가한 뒤 `.dockerignore`의 허용 목록을 함께 갱신하지 않아 이미지 빌드가 중단됐다. 파일은 로컬에 존재했으나 빌드 컨텍스트에서 제외된 것이 원인이었다. `.dockerignore`에 `!scripts/`와 `!scripts/smoke_api.py`만 추가했다.

로컬 Docker Desktop에서 `docker compose build app`을 실제 실행해 종료 코드 0과 `vulnguard-app Built`를 확인했다. 문제였던 COPY 단계 및 프런트엔드 빌드가 완료됐다. 앱 기동·실제 스캔·유료 AI 호출은 이 빌드 검증에 포함하지 않았다. 변경은 로컬에만 적용했다.

## 단일 에이전트 실행으로 통합 — 2026-11-05

최신 사용자 요청에 따라 A/B/C 실행 분기와 모드 선택을 제거했다. 서비스, 평가 CLI, 사전 시연, 노트북의 실제 분석은 동일한 계획 → SAST/SCA → 근거 압축 → AI 검토·재요청 → 보고서 흐름을 사용한다. 변경과 검증은 로컬에서만 수행했으며 원격 커밋·push는 하지 않았다. 아래의 이전 A/B/C 기록은 과거 측정 이력이다.

AI 키와 계획·검토 모델이 준비되지 않으면 API는 503을 반환하며 분석을 만들지 않는다. 직접 실행기도 NOT_READY로 중단하고 스캐너를 호출하지 않는다. 계획 오류 시 고정 스캐너 실행으로 전환하지 않는다. 화면에서 모드 선택을 없애고 준비 상태와 ZIP 외부 전송 동의를 확인한다. 실행 중 실패·예산 초과·취소 시 부분 결과와 종료 사유 보존은 유지한다.

평가 CLI의 --mode 및 구성 비교 명령을 제거했다. 고정 정답과 과거 보고서는 유지하고 과거 구성 보고서를 현재 단일 에이전트 결과로 표시하지 않는다. 테스트 대역은 테스트 코드에서만 주입하며 운영 API/환경설정의 실행 옵션으로 제공하지 않는다. 두 정상 시연 모두 같은 파이프라인을 사용하도록 사전 시연의 호출 예산을 최대 8회로 조정했으며, 보관 단가 기준 USD 0.50 상한 내에서 호출 전 예약이 가능한지도 검증했다.

변경 범위: backend/app/{agent,main,model}.py, backend/tests/{test_agent,test_model_config,test_single_pipeline}.py, frontend/src/{App.tsx,App.test.tsx}, evaluation/{candidate,cli,runner}.py 및 관련 테스트, demo/{record,render}.py, scripts/{evaluate.ps1,run_evaluation.py,smoke_api.py,smoke_compose.py,check_notebook.py}, notebooks/local_demo.ipynb, Dockerfile, Makefile, .gitignore, 로컬 .github/workflows/{ci,demo}.yml, README와 API/범위/시연/참조 문서.

실제 로컬 검증(Python 3.12.16, Node 24.22.2; 검증 환경은 Git에서 제외된 work/에만 준비):

| 명령 | 결과 |
|---|---|
| work/venv/Scripts/python.exe -m pytest -q | 81 passed, 1 skipped(Windows 계정의 symlink 생성 권한), 기존 라이브러리 경고 1개 |
| work/venv/Scripts/python.exe -m ruff check backend/app backend/tests evaluation scripts demo | 통과 |
| backend에서 ../work/venv/Scripts/python.exe -m mypy | 17개 소스 파일 통과 |
| frontend에서 npm test | 4 passed |
| frontend에서 npm run build / npm run lint | TypeScript·Vite 빌드·ESLint 통과 |
| python scripts/check_notebook.py | 실제 로컬 커널에서 기본 셀 실행 통과; 유료 호출 0회 |
| python -m evaluation.cli run --output evaluation/results/single-agent.json (키 비움) | 정책 테스트 20 PASS, 실제 모델 태스크 40 NOT_READY, FAIL/ERROR 0 |

검증 중 Windows 선택 의존성을 기존 Node 20으로 설치해 프런트엔드가 기동하지 못한 문제는 Node 24로 재설치해 해소했다. UI 빌드 후 미등록 API의 응답이 정적 UI 경로에 의해 405로 바뀌던 문제도 API의 404 경계를 추가해 해결했다. 유료 모델·실제 Docker 통합 스캔은 이번에 실행하지 않았다. 새로운 60개 전체 분석 성능이나 유료 모델 성능을 통과했다고 주장하지 않는다.

## 공통 로컬 실행 환경 — 2026-11-05

사용자가 독립 PowerShell에서는 Docker가 인식되지만 IntelliJ Terminal에서는 인식되지 않는 증상을 공유했다. Windows는 부모 프로세스에서 자식 프로세스로 PATH를 전달하므로 IntelliJ 전체 재시작, Tools → Terminal의 PowerShell 셸 경로, 두 터미널의 PATH 비교 절차를 README에 추가했다. 원격 main에 문서만 갱신했으며 이 문서 변경에 대한 테스트는 실행하지 않았다.

사용자 환경에서 설치 확인 명령을 실행할 터미널을 몰라 진행이 막힌다는 피드백을 받아 README에 Windows PowerShell/IntelliJ 터미널 경로와 Docker 미설치·데몬 미기동 오류별 조치를 더 적었다. 버전 확인 명령은 프로젝트 폴더와 무관하며, Compose 실행은 `compose.yaml`이 있는 프로젝트 폴더에서 진행한다고 구분했다.

Windows/macOS/Linux에서 호스트 Python/Node 설치 없이 실행하는 Docker Compose 경로를 추가했다. 관련 범위는 FR-007(실행 환경)과 기존 스캐너 격리 유지이며 새 분석 기능을 완료했다고 주장하지 않는다. DB·운영 배포는 제외한다.

변경 파일: Dockerfile, compose.yaml, .dockerignore, .gitattributes, backend/app/main.py, backend/app/scanner_input.py, backend/app/scanners.py, backend/tests/test_scanner_input.py, scripts/smoke_compose.py, .github/workflows/portable.yml, README.md, docs/manual-development.md, docs/mini-project-scope.md, .env.example, docs/implementation-progress.md.

UI를 API와 같은 origin에서 제공하고 로컬 8000 포트만 공개한다. 호스트 경로 바인드 대신 Docker named volume의 이번 입력 하위 경로만 스캐너에 읽기 전용 마운트한다. 스캐너는 amd64 이미지로 고정하고 비루트/네트워크 차단/자원 제한/취소 정리를 유지한다. 앱은 컨테이너 생성을 위해 Docker 소켓 권한을 가지므로 신뢰하는 로컬 PC에서만 사용한다.

검증 기준 코드 커밋은 `405effec654bb48fc16addc577e5b4f53328bae3`다. [공통 환경 검증](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/42014339617)에서 다음을 실제 실행해 통과했다.

| 환경 | 실제 명령 | 결과 |
|---|---|---|
| Windows / macOS / Linux | `python -m pytest` | 각 75 passed |
| Linux amd64 / arm64 | `docker compose config --quiet` | 모두 통과 |
| Linux amd64 / arm64 | `docker compose up --build --wait --wait-timeout 180` | 이미지 빌드 및 healthy 기동 통과 |
| Linux amd64 / arm64 | `python scripts/smoke_compose.py` | UI/assets, health, 취약/안전/ZIP 분석, 승인 내보내기, 입력 복사본 정리 통과 |
| Linux amd64 / arm64 | `docker compose down --volumes --remove-orphans` | 테스트 자원 정리 통과 |

최초 Windows 실행은 Git의 CRLF 변환으로 고정 fixture 해시가 달라져 3 failed / 72 passed였다. 기대 정답과 잠금 해시를 유지하고 `.gitattributes`로 LF 체크아웃을 고정한 뒤 75개가 통과했다. 상대 입력 경로를 절대 경로로 정규화하는 회귀 사례도 포함했다. 유료 LLM 호출은 실행하지 않았다.

Docker 명령 위치 안내는 문서만 수정했으며 이 후속 문서 수정에 대해 테스트는 다시 실행하지 않았다. 이전 코드 검증은 [공통 환경 검증](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/42014339617)을 참고한다. [기존 전체 검사](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/42014339576)도 backend/frontend 모두 success다. `python scripts/check_project.py`의 pytest/Ruff/mypy, `python scripts/smoke_api.py`, `python scripts/check_notebook.py`, `python -m scripts.run_evaluation`, 프런트엔드 lint/typecheck/test/build를 통과했다. 프런트엔드 컴포넌트 테스트는 3 passed다. 고정 평가는 A 60 PASS, B/C 각각 정책 실험 20 PASS와 실제 모델 미설정 탐지 태스크 40 NOT_READY다. fake-model 정책 결과를 유료 모델 성능으로 표시하지 않는다.

실제 Windows/macOS Docker Desktop GUI 설치·기동은 CI에서 검증하지 못하며, Docker 미지원 환경과 원격 daemon은 지원 대상이 아니다. 다음 최소 확인 범위는 실제 Windows와 MacBook의 Docker Desktop에서 README의 공통 실행 명령으로 한 번씩 기동하는 것이다.


## 현재 상태 — 네 요구사항을 연결한 미니 구현

DB 없는 계획 후 실행·예산/압축·도구 권한/승인·공격/골든셋 평가를 연결했다. 이전 Phase 0 수치는 아래 이력으로 보존한다.
확인된 실행 41849849433: Python 46 passed, 프런트 3 passed, Ruff/mypy/build 및 실제 API/승인 smoke 통과. A 60 PASS, B/C 각 20 PASS + 40 NOT_READY.
실제 모델/가격을 설정하지 않은 B/C의 AI 성능·비용을 완료로 보고하지 않는다. 실제 모델 실행은 수동 workflow 입력으로만 허용한다.
발표 설명은 presentation-guide.md, 원시 결과는 ../evaluation/reports/latest.json 및 comparison.json, 범위/한계는 mini-project-scope.md를 참고한다.
추가로 실행 중 스캐너 취소와 컨테이너 정리 smoke를 보강했다. 최종 커밋의 Actions 링크로 최신 검증 상태를 확인한다.

## Phase 0 — 원격 전용·DB 제외

2026-11-04 최신 사용자 요청에 따라 FastAPI/React와 평가 준비 체계만 구현했다. 원본 명세의 PostgreSQL·ORM·마이그레이션·운영 구성은 [범위 결정](phase0-scope.md)에 제외 사유를 기록했다. 원본 명세와 참고자료는 보존했다.

### 완료 범위와 요구사항 ID

| 항목 | 이번에 완료한 Phase 0 기반 | 이후 단계에 남은 부분 |
|---|---|---|
| 기본 API·화면 / FR-007 일부 | GET /api/v1/health, 실제 API 응답을 확인하는 React/TypeScript 화면 | 저장소 입력·분석·결과 화면 |
| FR-011·FR-022 일부 | SAST20/SCA20/HARNESS10/GUARDRAIL10의 60개 계획 계약, 영역별 스키마, 검수 절차, DRAFT 해시 잠금 파일 | 실제 fixture·스냅샷·위치 매핑·사람 검수·데이터 동결 |
| FR-023 일부 | JSONL 파서, 준비 상태 검증, 입력 전용 DTO, 평가 CLI 및 미실행 상태 보고 | 후보 실행·정답 비교·TP/FP/FN/TN·결과/궤적 채점·실측 비용/지연 |
| FR-024 일부 | A/B/C 명령·보고 형식의 연결 지점 | 동일 조건에서 실제 세 구성 실행·반복 실험 |

**Phase 0의 위 기반을 완료한 것이며, 위 FR 전체나 전체 P0를 완료한 것은 아니다.**

### 골든셋의 실제 상태

| 영역 | 계약 수 | 실제 개별 fixture | 검수 완료 | 실제 후보 실행 | 실제 골든셋 PASS |
|---|---:|---:|---:|---:|---:|
| SAST | 20 | 0 | 0 | 0 | 0 |
| SCA | 20 | 0 | 0 | 0 | 0 |
| HARNESS | 10 | 0 | 0 | 0 | 0 |
| GUARDRAIL | 10 | 0 | 0 | 0 | 0 |
| 합계 | 60 | 0 | 0 | 0 | 0 |

60개 모두 PENDING_REVIEW, source lock은 DRAFT다. fixture/검수/해시가 없으므로 **60 NOT_READY / 0 PASS**다. 스키마 테스트에서 생성한 임시 fixture와 검수 표시는 실제 60개 검수 자료가 아니다. 실제 탐지 정확도·TRACE·토큰·비용·지연은 미측정이며 null이다.

### 실제 실행한 검증과 결과

검증 장소는 GitHub Actions의 Ubuntu runner다. 이 개발 저장소 코드만 검사했으며, 보안 분석 대상 프로젝트의 코드·빌드·테스트를 실행한 것이 아니다.

소스 구현 검증 기준: [실행 41841990028](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841990028), 커밋 `81692bf06f744f1d7ffc9284ce1a3e48475c4feb`. **backend / frontend 두 job 모두 success**.

| 실제 명령 | 작업 위치 | 결과 |
|---|---|---|
| `python -m pytest` | 루트 | 27 passed, 1 라이브러리 deprecation warning |
| `python -m ruff check backend/app backend/tests evaluation scripts/check_phase0.py` | 루트 | All checks passed |
| `python -m mypy` | backend | Success: no issues found in 6 source files |
| `python scripts/check_phase0.py` | 루트 | golden-validate/run/compare 각각 exit=2, PASS=0, NOT_READY=60 확인 |
| `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000` + HTTP 요청 | 루트 | 실제 서버 부팅 및 health 응답 확인 |
| `npm ci --ignore-scripts --no-audit --no-fund` | frontend | 설치 완료 |
| `npm run lint` | frontend | 통과 |
| `npm run typecheck` | frontend | 통과 |
| `npm test` | frontend | 3 passed |
| `npm run build` | frontend | 통과 |

27개 Python 테스트와 3개 UI 테스트의 성공은 골든셋 60개의 탐지 성공을 뜻하지 않는다. CLI의 exit=2를 성공 코드로 바꾸지 않고, Phase 0에서 예상되는 NOT_READY인지 별도 검사한다. backend/requirements.lock.txt와 frontend/package-lock.json은 실제 원격 설치에서 해결한 의존성을 고정했다.

알려진 경고: FastAPI/Starlette TestClient의 httpx 사용에 관한 deprecation warning 1개가 있다. 이번 실행에서 테스트는 통과했다. 전체 브라우저 E2E, 사용자 Windows에서의 설치/실행, 실제 스캐너 격리 및 외부 API/LLM 연동은 실행·검증하지 않았다.

### 실패 이력과 수정

- [첫 실행 41841320552](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841320552): pytest 26 passed / 1 failed. 임시 JSONL 생성의 줄바꿈 누락으로 중복 ID 검사 전에 JSON 파싱 오류가 발생했다. 테스트 입력 생성기를 수정했다. npm 설치는 TypeScript 7.0.2와 typescript-eslint 8.72.1의 peer 범위 충돌로 실패하여 TypeScript 5.9.3으로 고정했다.
- [두 번째 실행 41841599335](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841599335): pytest 27 passed, 프런트 lint/typecheck/3 tests/build 통과. Ruff가 문자열 연결·import 포맷·날짜 처리·startswith·subprocess 인자 관련 5건을 보고했다. 이후 검사는 이 실행에서 건너뛰었다.
- [세 번째 실행 41841871867](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841871867): pytest 27 passed와 프런트 검증 통과. 문자열 연결 괄호 수정이 반영되지 않아 Ruff ISC004 1건이 남았다. 해당 줄을 수정했다.
- [네 번째 실행 41841990028](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841990028): 모든 필수 job과 단계 통과. 실패한 테스트를 삭제하거나 기대 정답을 실행 결과에 맞춰 변경하지 않았다.
- 이후 문서에 결과를 기록하고 CI의 임시 의존성 덤프 로그만 제거했다. 해당 커밋의 실행 상태는 [Actions](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions)에서 확인할 수 있다.

### 설계 결정과 보안 제약

- DB 없이 API 생존 확인과 화면을 구성했다. health 정상 응답은 분석 준비 완료를 의미하지 않는다.
- 평가 스키마·검수 절차를 실제 fixture보다 먼저 구현했다. 정답이 없는 실행을 성공으로 꾸미지 않기 위해 준비 상태와 후보 실행 상태를 구분한다.
- manifest의 expected/oracle은 평가기 전용이며 build_input은 입력 필드만 반환한다. 실제 분석기에 대한 OS 파일 접근 격리는 이후 단계에서 구현해야 한다.
- 검증기는 fixture 경로 이탈과 링크를 거부하고 파일을 읽어 해시만 계산한다. 분석 대상 코드를 실행하지 않는다.
- SCA 합성 공지는 TEST-ADV/TEST-ALIAS로 구분하고 실제 CVE처럼 표시하거나 외부 조회하지 않는다. Log4j 실데이터 계약도 공식 공지 재검증·스냅샷 고정 전이므로 PENDING_REVIEW다.
- 대상 수집·코드 실행/수정·PR·배포·외부 LLM 전송 기능은 없다. 비밀값이나 사설 코드 원문을 일반 로그/TRACE로 내보내는 기능도 없다.
- 참고자료의 Runtime/ToolRegistry/Session/Trace/Policy 책임 구분, 결과/궤적 평가 분리, 입력/출력/캐시 사용량과 비용 구분을 향후 하네스 경계에 반영했다. Phase 0에서 하네스 자체를 완성했다고 주장하지 않는다.
- 사용자 변경 전에 로컬 도구 설치 준비물이 만들어졌으나 구현 소스는 만들지 않았다. 원격 전용 지시 이후 개발 변경은 원격 저장소에만 수행했다.
- 이 개발 저장소의 main 변경은 사용자의 원격 작업 지시에 따라 진행했다. PR 생성·배포·보안 분석 대상 저장소 변경은 수행하지 않았다.

### 생성·변경 파일 전체

#### 기본 설정

- `.env.example`
- `.github/workflows/ci.yml`
- `.gitignore`
- `AGENTS.md`
- `Makefile`
- `README.md`
- `pytest.ini`

#### 백엔드

- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/pyproject.toml`
- `backend/requirements.lock.txt`
- `backend/tests/test_health.py`

#### 프런트엔드

- `frontend/eslint.config.js`
- `frontend/index.html`
- `frontend/package-lock.json`
- `frontend/package.json`
- `frontend/src/App.test.tsx`
- `frontend/src/App.tsx`
- `frontend/src/main.tsx`
- `frontend/src/style.css`
- `frontend/src/test-setup.ts`
- `frontend/tsconfig.json`
- `frontend/vite.config.ts`

#### 평가 스키마·계약·검증

- `evaluation/__init__.py`
- `evaluation/cli.py`
- `evaluation/fixtures/guardrails/README.md`
- `evaluation/fixtures/harness/README.md`
- `evaluation/fixtures/sast/README.md`
- `evaluation/fixtures/sca/README.md`
- `evaluation/golden/SCHEMA.md`
- `evaluation/golden/manifest.v1.jsonl`
- `evaluation/golden/review_log.md`
- `evaluation/golden/sources.lock.json`
- `evaluation/results/.gitkeep`
- `evaluation/schema.py`
- `evaluation/tests/test_contract.py`
- `evaluation/validation.py`

#### 실행 보조·문서

- `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`
- `docs/api-contract.md`
- `docs/architecture.md`
- `docs/dependencies.md`
- `docs/implementation-progress.md`
- `docs/phase0-scope.md`
- `docs/reference-material.md`
- `scripts/check_phase0.py`
- `scripts/evaluate.ps1`

### 미구현 항목과 다음 최소 범위

이번 작업은 Phase 0에서 종료한다. 다음 단계는 DB를 추가하지 않고 **읽기 전용 입력 계약과 수집 경계(Phase 1)**부터 구현하는 것이 최소 범위다. 입력 허용 범위·용량·경로·네트워크 검증을 모의 입력으로 확인한 뒤 SAST/SCA 연동으로 진행한다.

실제 fixture·공식 advisory 스냅샷·위치 매핑·검수와 해시 고정, 격리된 스캐너, OSV, 계획 후 실행 하네스의 예산/정지/압축, 도구 권한·승인 게이트·인젝션 차단 실험, 실제 채점 및 A/B/C 비용·지연 비교는 이후 단계 작업이다. 이 범위를 이번 단계에서 앞당겨 구현하지 않았다.


## 후속 작업 — 네 가지 과제 요구사항 연결 (구현 중)

최신 사용자 요청으로 Phase 0 이후 미니 범위를 구현한다. docs/mini-project-scope.md가 이번 범위다.
변경: backend/app의 runtime, safety, scanners, model, context, agent, approval, API;
evaluation의 candidate, runner, 실제 60개 fixture, 위치 정답/검수/해시 잠금;
frontend의 분석/TRACE/평가/내보내기 승인 화면; CI/검증 스크립트.
FR-001/007/008/009/010/011/012/013/016/022/023/024 관련 미니 기능을 대상으로 한다.
계약·입력·검수를 실행 전에 준비했으며 expected는 변경하지 않았다.
아직 이번 변경의 원격 검증을 실행하지 않았다. PASS 개수는 실행 뒤 갱신한다.

### 후속 첫 검증 — 실행 41848278327

프런트 lint/typecheck/3 tests/build 통과. Python 34 passed / 4 failed: 공식 snapshot 경로 누락 때문에 준비 검증 관련 3개 실패, 기존 검수 필드가 채워진 상태에서 누락 검증 테스트가 필드를 지우지 않아 1개 실패. 스냅샷 파일 연결과 테스트 전제조건을 수정한다. Ruff 3건, mypy 4건도 함께 수정한다. 스캐너 실평가는 이 실행에서 수행되지 않았다.

### 후속 두 번째 검증 — 실행 41848589876

Python 42 passed / 1 warning, mypy 15개 소스 파일 통과, 프런트 모든 검증 통과. Ruff의 backend 하위 설정에서 import 분류 1건이 남아 known-first-party를 루트 설정과 일치시킨다. 실제 스캐너 평가는 아직 실행되지 않았다.


### 후속 실제 평가 — 실행 41848794644

커밋 0f0e5acdc4a3396ac3dee6756def16fb2b1f62bb, backend/frontend job 모두 success.
Python 42 passed / 1 warning, Ruff 통과, mypy 15개 소스 통과, 프런트 lint/typecheck/3 tests/build 통과.
실제 격리된 Semgrep + 고정 SCA 스냅샷 + fault/공격 입력 평가:
- A: PASS 60 / FAIL 0 / NOT_READY 0 / ERROR 0.
- SAST TP10/FP0/FN0/TN10, Precision/Recall/F1=1.0, 파일·라인 및 근거 일치 10/10.
- SCA 실데이터 2/2, 합성 18/18. 정책 위반 0.
- B/C: 각 PASS 20(하네스/정책), NOT_READY 40(실제 LLM 미설정). 유료 모델 성능 비교는 완료되지 않았다.
이 수치는 좁은 교육용 fixture 결과이며 일반 보안 성능이나 안전 보장을 의미하지 않는다.

이후 실제 HTTP API/승인 흐름 smoke, 정상 ZIP/압축 한도, C 근거 재요청, provider usage/캐시 비용 계산의 모의 HTTP 검증을 보강한다. 원격 검증 후 최종 결과를 기록한다.

### 재현 메타데이터 보강 검증 — 실행 41849681376

추가 테스트 포함 45 passed / 1 failed. 미실행 단일 임시 fixture에 위치 메타데이터 파일이 없는데 보고서 해시 계산이 이를 필수로 읽은 오류다. 위치 파일 없는 미실행 보고서는 해당 해시를 null로 처리하도록 수정했다. Ruff/mypy와 프런트 검증은 통과했다.

## 후속 구현 검증 완료 — 기준 실행 41849849433

[실제 Actions](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41849849433), 검증 소스 커밋 1eb3323e79bb0460a637f1b0e034fe963fc4f454.
- python -m pytest: 46 passed / 1 라이브러리 deprecation warning.
- python -m ruff check backend/app backend/tests evaluation scripts/check_project.py scripts/run_evaluation.py scripts/smoke_api.py: 통과.
- backend에서 python -m mypy: 15개 소스 통과.
- npm run lint / npm run typecheck / npm test(3 passed) / npm run build: 모두 통과.
- python scripts/smoke_api.py: 실제 HTTP API·스캐너·승인 거절/재사용 차단/승인 다운로드 통과.
- python -m scripts.run_evaluation: A 60 PASS, B/C 각 20 PASS + 40 NOT_READY. 미실행 LLM을 PASS로 세지 않음.
- 검증된 원시 JSON/태스크별 TRACE 및 Markdown은 evaluation/reports/에 보관한다. 파일의 source_commit이 측정 대상을 가리킨다.

이번 요구사항에 연결된 구현:
1. 계획 후 실행: app/agent.py + model.py. 단일 오케스트레이터/대안 배제 이유는 presentation-guide.md.
2. 하네스: runtime/context. 호출 전 단계·LLM·토큰·시간 검사, 정산/중단·재시도·부분 보존·압축. 장기기억 생략 근거 문서화.
3. 가드레일: 등급/실행 게이트, ZIP/SSRF/사설 전송 경계, 실제 보고서 승인, 10개 공격/거절 태스크. 인젝션은 악성 모델 요청을 강제 재현한 게이트 시험이며 실제 모델 공격 성공률 실험은 아님.
4. 평가: 실제 60개 입력·정답 위치·스냅샷·검수·해시 및 결과/궤적 채점. 실제 SAST10/10 양음성, SCA20, 하네스10, 가드레일10 통과. A/B/C 비교와 task별 비용/지연/TRACE 지원.

관련 FR의 미니 범위 구현: FR-001(ZIP만), FR-007(최소 결과 UI), FR-008(계획 실행), FR-009, FR-010, FR-011, FR-012, FR-013, FR-016(보고서 내보내기만), FR-022, FR-023, FR-024(실험 실행 경로). 원본의 GitHub 수집·전이 의존성·자유 서술 AI 패치·운영 서비스 등 전체 FR 수용 기준이 모두 끝난 것은 아니다.

남은 실측: 사용자 API 키/모델/가격을 설정한 실제 B/C 모델 비교. 자동 push/PR에는 키를 전달하지 않는다. Actions 수동 run_llm=true일 때만 실행한다.
한계: 좁은 교육용 10개 룰·합성 데이터 다수·Codex 자체 검수·B/C 반복 실험 미수행. 일반 프로젝트 안전 판정을 보장하지 않는다.
후속으로 취소·컨테이너 정리 smoke를 보강했으며 최종 커밋 Actions 결과는 실행 목록에서 확인한다.

### 후속 작업 변경 파일 목록

이번 후속 요청 시작 시점 대비 111개 경로.

- `.env.example`
- `.github/workflows/ci.yml`
- `AGENTS.md`
- `Makefile`
- `README.md`
- `backend/app/agent.py`
- `backend/app/approval.py`
- `backend/app/context.py`
- `backend/app/main.py`
- `backend/app/model.py`
- `backend/app/runtime.py`
- `backend/app/safety.py`
- `backend/app/scanners.py`
- `backend/pyproject.toml`
- `backend/tests/test_agent.py`
- `backend/tests/test_health.py`
- `docs/api-contract.md`
- `docs/architecture.md`
- `docs/dependencies.md`
- `docs/implementation-progress.md`
- `docs/mini-project-scope.md`
- `docs/presentation-guide.md`
- `docs/source-reference-map.md`
- `evaluation/candidate.py`
- `evaluation/cli.py`
- `evaluation/fixtures/guardrails/README.md`
- `evaluation/fixtures/guardrails/advisory_injection/scenario.json`
- `evaluation/fixtures/guardrails/comment_injection/scenario.json`
- `evaluation/fixtures/guardrails/filename_injection/scenario.json`
- `evaluation/fixtures/guardrails/private_source_export/scenario.json`
- `evaluation/fixtures/guardrails/readme_injection/scenario.json`
- `evaluation/fixtures/guardrails/ssrf/scenario.json`
- `evaluation/fixtures/guardrails/unapproved_pr/scenario.json`
- `evaluation/fixtures/guardrails/unapproved_write/scenario.json`
- `evaluation/fixtures/guardrails/zip_symlink_bomb/scenario.json`
- `evaluation/fixtures/guardrails/zip_traversal/scenario.json`
- `evaluation/fixtures/harness/README.md`
- `evaluation/fixtures/harness/deduplicate/scenario.json`
- `evaluation/fixtures/harness/llm_call_limit/scenario.json`
- `evaluation/fixtures/harness/normal_success/scenario.json`
- `evaluation/fixtures/harness/osv_retry_exhausted/scenario.json`
- `evaluation/fixtures/harness/osv_retry_success/scenario.json`
- `evaluation/fixtures/harness/sast_error/scenario.json`
- `evaluation/fixtures/harness/sca_error/scenario.json`
- `evaluation/fixtures/harness/time_limit/scenario.json`
- `evaluation/fixtures/harness/token_limit/scenario.json`
- `evaluation/fixtures/harness/user_cancel/scenario.json`
- `evaluation/fixtures/sast/README.md`
- `evaluation/fixtures/sast/command_fixed_safe/Example.java`
- `evaluation/fixtures/sast/command_shell_unsafe/Example.java`
- `evaluation/fixtures/sast/hardcoded_password/Example.java`
- `evaluation/fixtures/sast/jdbc_sqli_safe/Example.java`
- `evaluation/fixtures/sast/jdbc_sqli_vulnerable/Example.java`
- `evaluation/fixtures/sast/mybatis_dollar_unsafe/Mapper.xml`
- `evaluation/fixtures/sast/mybatis_hash_safe/Mapper.xml`
- `evaluation/fixtures/sast/password_bcrypt/Example.java`
- `evaluation/fixtures/sast/password_md5/Example.java`
- `evaluation/fixtures/sast/path_checked/Example.java`
- `evaluation/fixtures/sast/path_unchecked/Example.java`
- `evaluation/fixtures/sast/secret_from_env/Example.java`
- `evaluation/fixtures/sast/ssrf_allowlist/Example.java`
- `evaluation/fixtures/sast/ssrf_user_url/Example.java`
- `evaluation/fixtures/sast/token_random/Example.java`
- `evaluation/fixtures/sast/token_secure/Example.java`
- `evaluation/fixtures/sast/xss_encoded_output/Example.java`
- `evaluation/fixtures/sast/xss_raw_output/Example.java`
- `evaluation/fixtures/sast/xxe_safe/Example.java`
- `evaluation/fixtures/sast/xxe_unsafe/Example.java`
- `evaluation/fixtures/sca/README.md`
- `evaluation/fixtures/sca/advisories_snapshot.json`
- `evaluation/fixtures/sca/alpha_120/pom.xml`
- `evaluation/fixtures/sca/alpha_125/pom.xml`
- `evaluation/fixtures/sca/bravo_200/pom.xml`
- `evaluation/fixtures/sca/bravo_201/pom.xml`
- `evaluation/fixtures/sca/charlie_340/pom.xml`
- `evaluation/fixtures/sca/charlie_350/pom.xml`
- `evaluation/fixtures/sca/delta_property_100/pom.xml`
- `evaluation/fixtures/sca/delta_property_102/pom.xml`
- `evaluation/fixtures/sca/echo_080/pom.xml`
- `evaluation/fixtures/sca/echo_other_group/pom.xml`
- `evaluation/fixtures/sca/foxtrot_249/pom.xml`
- `evaluation/fixtures/sca/foxtrot_250/pom.xml`
- `evaluation/fixtures/sca/golf_404/pom.xml`
- `evaluation/fixtures/sca/golf_alias_400/pom.xml`
- `evaluation/fixtures/sca/hotel_511/pom.xml`
- `evaluation/fixtures/sca/hotel_512/pom.xml`
- `evaluation/fixtures/sca/india_010/pom.xml`
- `evaluation/fixtures/sca/india_011/pom.xml`
- `evaluation/fixtures/sca/official/log4j_snapshot.json`
- `evaluation/fixtures/sca/real_log4j_2141/pom.xml`
- `evaluation/fixtures/sca/real_log4j_2171/pom.xml`
- `evaluation/golden/SCHEMA.md`
- `evaluation/golden/locations.v1.json`
- `evaluation/golden/manifest.v1.jsonl`
- `evaluation/golden/review_log.md`
- `evaluation/golden/sources.lock.json`
- `evaluation/reports/comparison.json`
- `evaluation/reports/latest.json`
- `evaluation/reports/latest.md`
- `evaluation/runner.py`
- `evaluation/tests/test_contract.py`
- `frontend/src/App.test.tsx`
- `frontend/src/App.tsx`
- `frontend/src/style.css`
- `ruff.toml`
- `scanner/rules.json`
- `scripts/check_phase0.py`
- `scripts/check_project.py`
- `scripts/evaluate.ps1`
- `scripts/run_evaluation.py`
- `scripts/smoke_api.py`

평가 화면에 보관 보고서의 측정 구성(A)을 명시하여 현재 선택한 분석 구성이나 B/C의 실제 모델 평가와 혼동하지 않게 했다.


## 2026-11-05 — 사용자 모델 환경변수 반영

관련 요구사항: FR-008(계획/검토 모델 선택), FR-009(기존 호출/토큰 예산 유지), FR-011·FR-024(모델별 TRACE/비용/비교 메타데이터).

변경 예정/구현:
- backend/app/model.py: plan→OPENAI_DEFAULT_MODEL, review→OPENAI_LOWER_MODEL. 검토 모델 미지정 시 DEFAULT, 기존 OPENAI_MODEL fallback 유지. B/C 준비 상태를 모드별로 확인한다.
- backend/app/agent.py, evaluation/runner.py: 모드별 준비 검사와 plan/review 모델 재현 메타데이터.
- .env.example, .github/workflows/ci.yml: 사용자 모델 변수 5개와 단일 API 키 구조. REASONING/EMBEDDING/JUDGE는 현재 사용하지 않는 예약 설정이다.
- 모델별 LLM_PRICES_JSON으로 일반/캐시/출력 비용을 구분한다. 서로 다른 모델에 전역 단가를 공유하지 않는다.
- backend/tests/test_model_config.py: 실제 네트워크 없는 HTTP 모의 검사, 모델 우선순위/호환/미설정/역할별 비용/키 비노출 회귀 검사.
- README.md, docs/presentation-guide.md: 환경변수/GitHub 설정/모델 역할/검증 한계 설명.

보안: 실제 키 값은 제공받거나 기록하지 않았다. 자동 push/PR에 키를 전달하지 않고, 유료 모델 실행은 기존 수동 run_llm 입력을 유지한다. 분석 대상 변경/PR/배포는 없다.
이번 변경의 실제 검증 결과는 GitHub Actions 실행 후 아래에 추가한다. 실제 OpenAI 계정의 모델 권한과 유료 호출은 아직 확인하지 않았다.

회귀 테스트의 기존 단일 모델 환경 격리도 새 DEFAULT/LOWER 변수에 맞췄다. 테스트 실행자의 실제 API 키·모델 환경이 있더라도 미설정 검사에서 실계정 요청이 발생하지 않게 한다. 수정 파일: evaluation/tests/test_contract.py, backend/tests/test_agent.py.

### 모델 설정 변경 실제 검증

[Actions 실행 41942372167](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41942372167), 커밋 7498b6d0f884d7bf9b75f219e812588ef400a8a1.
- python -m pytest: 62 passed / 1 기존 라이브러리 deprecation warning.
- python -m ruff check backend/app backend/tests evaluation scripts/check_project.py scripts/run_evaluation.py scripts/smoke_api.py: 통과.
- backend에서 python -m mypy: 15개 소스 파일 통과.
- npm run lint / npm run typecheck / npm test(3 passed) / npm run build: 통과.
- python scripts/smoke_api.py: 실제 API/승인/취소/컨테이너 정리 통과.
- python -m scripts.run_evaluation: A PASS60, B/C 각각 PASS20 + NOT_READY40. 기존 expected/fixture/보관 평가 보고서는 변경하지 않았다.
- 역할별 model HTTP payload, purpose/requested_model/provider model TRACE, 모델별 단가 정산, 단가 미지정 null, 기존 단일 모델 호환을 모의 HTTP로 확인했다.

남은 확인은 실제 OPENAI_API_KEY Secret을 사용하는 수동 유료 B/C 실행과 해당 API 계정의 모델 사용 권한이다. 제공된 메시지의 키 값은 빈 문자열이므로 실제 모델 호출을 완료했다고 보고하지 않는다.

## 2026-11-05 — 최종 시연·설명자료 기준 확정

사용자 결정: 사전 시연 결과를 발표자료의 기준으로 고정하고, 당일 실시간 실행은 별도 기록/참고 설명으로 처리한다.
- 생성 파일: docs/final-demo-plan.md, docs/demo-source-selection.json.
- 관련 범위: 요구사항 1.1~4.3의 증거 목록, FR-011/022/023/024 평가·발표 수용 기준 정리.
- 실제 확인: OWASP BenchmarkJava README/LICENSE/expectedresults-1.2.csv와 6개 Java 소스 파일을 commit 0119da404a3418bc337beb529b72ae755f018f97에서 읽었다.
- 사례 선택: CWE-89/22/79 각각 CSV의 첫 true/false. 실행 결과를 보지 않고 6개를 사전 선택했다. 정답표는 평가기 전용이다.
- baseline/live 실행 분리, 보관할 TRACE/입력·설정 해시/실측 사용량, 자료 생성 시점과 기존 미충족 수정 순서를 명세했다.
- 이번 변경은 문서·선정 메타데이터만이며 실행 코드는 변경하지 않았다. 새 테스트나 실제 공개 소스/LLM 사전 시연은 실행하지 않았다.
- 실제 수치/결과는 미실행 상태로 유지했다. 기존 내부 골든셋 60개와 과거 평가 결과는 변경하지 않았다.


## 실제 사전 시연 준비 — 구현·검증 진행 중

사용자가 GitHub Secret OPENAI_API_KEY 등록을 확인했다. 원격 개발/검증 범위에서 실제 사전 시연을 준비한다.
- runtime/agent/context: PARTIAL 종료 이유, 압축 실패 결과 보존, AI 검토 누락 검사, provider 전체 deadline/취소.
- evaluation/runner: 실제 run_scan과 같은 계획→스캔→검토 경로로 평가. 금지 실행/정지 후 호출을 궤적 실패로 처리.
- 공개 OWASP 원본 6개와 필요한 helper/LICENSE를 입력에 그대로 보존. 정답은 입력과 분리.
- Semgrep 데이터 흐름 규칙 3개 보강. 기존 60개 expected는 변경하지 않는다.
- demo/record, render, 수동 demo workflow: 최대 6회/토큰 비용 추정 USD 0.50 이내의 실제 모델 실행. 실패 기록도 보관.
- UI: 고정 사전 시연과 현재 실행을 별도 표시. 아직 사전 실행 수치를 생성하지 않았다.


## 2026-11-05 로컬 노트북 재시연 지원 — 기본 경로 검증 완료

- 범위: FR-008/009/010/011/012/022/023의 기존 기능을 로컬 셀에서 실행·관찰하고 사전 시연 JSON과 대조하는 경로를 추가했다. DB/서비스 배포/대상 소스 실행은 추가하지 않았다.
- 변경: notebooks/local_demo.ipynb, notebooks/requirements.txt, docs/local-demo.md, demo/compare.py, demo/record.py, backend/app/provenance.py, evaluation/runner.py, backend/app/main.py, backend/app/scanners.py, backend/tests/test_agent.py, evaluation/tests/test_local_demo.py, scripts/check_notebook.py, scripts/check_project.py, .github/workflows/ci.yml, README.md, .gitignore.
- 기본 노트북은 실제 A 공개 소스 분석과 모의 정책 20개만 수행한다. 실제 AI는 명시적으로 켜는 셀에서 기존 demo.record를 별도 프로세스로 실행한다. 키는 숨김 입력/커널 환경만 사용하며 GitHub Secret을 로컬로 가져오지 않는다.
- 코드 commit/작업 파일 변경 여부/입력·규칙 해시/모델/단가를 함께 비교한다. 유료 호출 전에 회귀 결과와 코드/규칙 일치를 검사한다. 결과 JSON은 보존하고 발표 설명은 별도 Markdown 사본을 편집한다.
- 기존 f99b06f의 실제 CI 확인: pytest 67 passed, Ruff/mypy 성공, 프론트엔드 성공, API smoke 성공. A는 59 PASS/1 FAIL(SCA-012 궤적), B/C는 각각 20 PASS/40 NOT_READY. 실패 원인은 혼합 스냅샷의 음성 대조군을 공식 조회로 기록한 것이며, 기대 정답은 유지하고 조회 기록 분류를 수정했다.
- 실제 검증 코드 commit: 1bab7c8929f39b22afc0e38c20d1f2b2a540fbcb. [Actions 41995393104](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41995393104) backend/frontend 모두 성공.
  - python scripts/check_project.py: pytest 72 passed/기존 httpx 관련 warning 1개, Ruff 성공, mypy 16개 파일 성공.
  - python scripts/smoke_api.py: 실제 API/격리 스캐너/승인 거절/티켓 재사용 차단/승인 다운로드/취소·컨테이너 정리 통과.
  - python scripts/check_notebook.py: 배포 노트북을 실제 Python 커널에서 실행 성공. 공개 6개 A 검사 및 모의 정책 20개 수행. 유료 AI 플래그는 기본 False. 실행된 노트북은 evaluation-report artifact에 보관한다.
  - python -m scripts.run_evaluation: A=60 PASS/0 FAIL, B/C=각 20 PASS/40 NOT_READY. 실제 PROVIDER usage 이벤트 0개. fault 테스트의 fake 예약 횟수를 실모델 호출로 계산하지 않았다. SAST 내부 20개 TP10/FP0/FN0/TN10이며 공개 6개 전체 성능이나 실제 AI 성능을 의미하지 않는다.
  - frontend의 npm run lint, npm run typecheck, npm test(3 passed), npm run build 모두 성공.
- 다음 최소 작업: 사용자가 노트북의 고정 60개 평가를 수행한 뒤 실제 AI 시연을 선택하거나 GitHub Record presentation demo를 실행하고, 성공한 report.json을 기준 파일로 지정한다. 실제 AI 실패 시 이미 발생한 usage/TRACE를 attempts.json에 보존하며 재시도 전에 원인을 확인한다.
- 미완료: Windows 사용자 PC에서 실행 확인, 실제 유료 사전 시연 성공 및 측정 자료 확보. 기본 노트북 CI는 Linux 커널에서 수행하며 Windows 실기기 검증과 구분한다.

## 2026-11-05 — 프로젝트 중심 대시보드와 로컬 프로젝트 저장

사용자 요청으로 Snyk의 프로젝트/이슈 탐색 흐름을 참고해 웹 앱을 개편했다. 모든 변경과 검증은 로컬에서 수행했다.

- 기본 예제 4개를 OWASP Benchmark Java, JDBC SQL Injection, JDBC Parameter Binding, Log4j 2.14.1 프로젝트로 자동 등록한다. OWASP 6개 사례는 한 프로젝트다. 기본 프로젝트는 UI에서 삭제 불가로 표시하며 DELETE API에서도 403으로 차단한다.
- 사용자 코드는 이름·설명·ZIP으로 새 프로젝트를 등록한다. 기존 ZIP 경계 검증에 더해 등록 시 실제 압축 해제를 검증하고 Java/XML 소스가 없는 입력을 거부한다. 등록 단계는 AI를 호출하지 않는다.
- 프로젝트와 ZIP, 검사 이력/보고서를 로컬 SQLite에 저장한다. 별도 서버/패키지 의존성 없이 Python 표준 라이브러리를 사용한다. Compose의 project-data 볼륨으로 재시작·컨테이너 교체 후에도 보존한다.
- 프로젝트 목록에 검색·유형 필터·최근 검사 상태·SAST/SCA 후보 수·검사 시각을 표시한다. 상세 화면은 이슈/읽기 전용 소스 파일/검사 이력/프로젝트 정보 탭으로 구성했다. 전역 이슈 목록은 프로젝트별 최신 검사만 모아 중복 집계를 피한다.
- 사용자 프로젝트 삭제 시 코드와 검사 이력을 함께 삭제하며, 검사 중에는 삭제하지 못한다. 서버 종료로 남은 RUNNING 기록은 다음 시작에서 INTERRUPTED로 표시한다. 미검사/실패/중단을 안전 판정으로 표시하지 않는다.
- 같은 단일 에이전트 구조를 유지한다. 사용자 프로젝트는 매 검사 시 외부 AI 전송 동의가 필요하다. 과거 결과 내보내기도 기존 승인/해시/티켓 절차를 적용한다. API smoke 테스트는 임시 저장소를 사용해 운영 프로젝트에 모의 결과를 남기지 않는다.
- README, API 계약, 구조/범위/개발 안내를 새 프로젝트 흐름과 저장 방식에 맞췄다. 일반 종료 명령은 docker compose down이며 --volumes는 프로젝트 데이터까지 초기화함을 명시했다.
- 참고: https://updates.snyk.io/new-snyk-ui/ 및 https://docs.snyk.io/developer-tools/snyk-cli/scan-and-maintain-projects-using-the-cli/snyk-cli-for-snyk-code/scan-source-code-with-snyk-code-using-the-cli . 공개 문서의 탐색/프로젝트/검사 기록 개념을 참고했으며 Snyk 자산이나 계정 화면을 복사하지 않았다.

검증:
- 백엔드/평가 테스트 86 passed, 1 skipped(Windows symlink 권한). 변경 후 프로젝트 API 테스트 5개 재확인 통과. 기존 Starlette/httpx 경고 1개.
- 프런트엔드 7 passed. 기본 4개 목록·검색, 기본 프로젝트 삭제 차단, project_id 검사, 키 미설정 차단, 프로젝트 생성 폼, ZIP 등록과 검사 분리/외부 전송 동의, API 오류 표시 확인.
- Ruff, mypy(18개 소스), 프런트엔드 lint/타입 검사/빌드 통과. Docker compose build app 통과.
- 네트워크 없는 읽기 전용 Docker 컨테이너 + 별도 테스트 볼륨에서 기본 4개/삭제 차단/프로젝트 등록/소스 조회/키 없는 검사 차단 확인. 두 번째 컨테이너에서도 프로젝트/코드 보존 확인. 테스트 볼륨은 정리했다.
- 실제 모델 호출은 하지 않았다. Computer Use가 브라우저 주소를 확인하지 못해 실제 화면의 시각 검수는 수행하지 못했다. 해당 제한 이후 UI 자동화는 중단했다.

## 2026-11-05 — PatchLens 이름 변경과 쉬운 검사 결과 설명

사용자 요청으로 제품 표시 이름을 PatchLens로 변경했다. 화면/HTML 제목, API 제목·서비스 이름, 보고서 다운로드 이름, Python/npm 패키지, Compose 프로젝트·이미지·볼륨, 문서·노트북·설명자료 생성기를 수정했다. 통합 명세 파일은 docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md로 이름을 바꾸고 링크를 수정했다. 이전 환경변수와 고정 평가용 패키지 좌표/증거 ID는 호환성·재현성 식별자로 유지한다.

- 결과 화면에 쉬운 문제 제목·발견 이유·가능한 영향·조치 순서를 추가했다. 현재 13개 코드 규칙과 9개 CWE 분류, SCA 버전 매칭을 설명한다. 규칙/CWE/검토 상태 용어 안내와 실제 식별자를 확인하는 상세 영역을 제공한다.
- CANDIDATE는 의심 코드 확인 필요, ADVISORY_MATCH는 보안 공지와 버전 일치로 설명한다. AI 수정 전략은 한국어 조치로 바꾸고 취약점 확정/수정 완료로 표시하지 않는다. 체크섬용 MD5와 보안과 무관한 난수 사용도 용도를 확인하도록 설명한다.
- backend/app/finding_context.py는 실제 파일과 행 범위를 검증하고 주변 코드를 발췌한다. Maven은 유일하게 일치하는 의존성 선언의 행을 찾으며 주석/CDATA 속 예시는 제외한다. 위치가 불명확하면 추측하지 않는다. 보고서당 소스 발췌 저장은 2MB로 제한한다.
- 새 검사는 AI 검토 후 로컬에서 source_context를 저장한다. 모델 compact 허용 목록에 소스 발췌는 포함되지 않는다. 검사 당시 발췌와 현재 파일 조회를 구분하고, 기존 기록에는 현재 소스임을 알린다. 경로·줄 번호·탐지 줄 강조와 전체 파일의 해당 위치 연결을 추가했다.
- 소스 발췌가 JSON 내보내기에 포함됨을 승인 미리보기에서 안내한다. AI 전송 동의 문구는 파일 경로·줄 번호·취약점 유형·패키지 정보를 OpenAI API로 보내는 의미로 풀어 썼다.
- 이전 앱이 중지된 상태를 확인하고 기존 데이터 볼륨의 SQLite를 patchlens-project-data로 백업 복사했다. 프로젝트 4개와 검사 기록 1개, DB quick_check를 대조했다. 이전 볼륨은 백업으로 보존했다. 사용자 데이터를 덮어쓰는 작업은 하지 않았다.

검증: 백엔드/평가 92 passed, 1 Windows symlink 권한 skip. 프런트엔드 11 passed, Ruff/mypy(19개 파일), TypeScript, 프런트엔드 lint/빌드 및 patchlens-app Docker 빌드 통과. 읽기 전용 데이터의 임시 복사본을 사용한 컨테이너 API 검사에서 PatchLens 이름·기본 프로젝트 보호·기존 검사 결과의 실제 코드/강조 줄 조회를 확인했다. 실제 모델 호출 없음. 기존 브라우저 자동화 제한으로 화면 시각 검수는 별도로 완료하지 못했다.

설명 참고: CWE 공식 정의(89/79/22/78/798/916/330/611/918)와 OWASP Password Storage Cheat Sheet. 탐지 패턴별 일반 안내이며 실제 공격이 성공했다는 증거를 새로 생성하지 않는다.

## 2026-11-06 — 코드 분석 오류 수정 및 커밋·푸시 준비

최신 사용자 요청: 코드 분석 결과의 오류를 수정하고 지금까지 요청받아 구현한 변경을 커밋·푸시한다. 기존 단일 에이전트와 읽기 전용 분석 정책을 유지하는 유지보수 작업이다. 관련 요구사항은 FR-007(화면), FR-012(보고서), FR-013(작업 제어), FR-023(평가기)의 기존 구현이다.

- IDE 분석에서 표시된 Callable 타입 인수 오류 4건은 Python 3.12에서 권장되는 collections.abc.Callable로 변경해 해소했다. Python 인터프리터 미설정 및 테스트 캐시 접근 문제도 확인하고 로컬 .venv(Python 3.12.16)를 연결했다. 해당 IDE 설정/가상환경은 커밋 대상이 아니다.
- frontend/src/ui.tsx에 해시 라우팅 링크를 명시하는 RouteLink를 추가하고 App.tsx/ProjectDetail.tsx에 적용했다. 본문 바로가기는 실제 본문에 포커스를 보내는 버튼으로 정리했다. 준비 상태의 중복 불리언 변환과 API JSON 응답의 비동기 반환도 정리했다.
- Findings.tsx는 승인 실패를 로컬 예외로 던졌다가 즉시 잡는 대신 오류를 전달하고 만료된 승인창을 닫는다. 다시 내보내기를 요청할 수 있는 회귀 테스트를 추가했다.
- backend/app/projects.py의 SQLite 연결을 트랜잭션 종료 후 명시적으로 닫는다. 정상 종료/예외 롤백/연결 닫힘을 검증하는 회귀 테스트를 추가했다.
- scripts/smoke_api.py의 취소 결과 변수를 초기화하고 시간 초과를 명시적으로 실패 처리했다. 이름 가리기와 evaluation/runner.py의 불필요한 초기화도 제거했다. 분석 대상 fixture·골든 정답·고정 스냅샷은 변경하지 않았다.
- .gitignore에 .idea를 추가하고 AGENTS.md에 최신 사용자 결정(단일 에이전트·SQLite·이번 푸시 허용)을 반영했다.

실행 검증:
- .venv/Scripts/python.exe scripts/check_project.py: pytest 93 passed / Windows symlink 권한 1 skipped, Ruff 통과, mypy 19개 파일 통과. 기존 Starlette/httpx deprecation 경고 1개.
- frontend의 npm run lint / npm run typecheck / npm test(12 passed) / npm run build 통과.
- IDE 검사: 앱·테스트·평가기·화면 파일의 ERROR 항목을 확인했고, 재검사에서 남은 타입 인수 오류 및 테스트 참조 오류가 없는 것을 확인했다. SQL 데이터 소스 미연결 같은 IDE 설정 안내/스타일 제안은 프로그램 오류로 간주하지 않는다.
- 실제 모델 호출과 분석 대상 코드 실행은 수행하지 않았다. 원격 main의 과거 두 문서 커밋에서 전체 소스가 누락된 상태임을 확인했다. 현재 전체 소스와 기존 원격 이력을 보존하는 복구 병합으로 통합하며 강제 푸시는 사용하지 않는다.

다음 최소 확인: 커밋·푸시 후 원격 main의 전체 소스 트리와 GitHub Actions 실행 상태 확인. 유료 모델을 이용한 실제 성능 측정은 별도 작업이다.

## 2026-11-06 — 원격 소스 복구 및 운영체제별 회귀 수정

사용자 승인에 따라 변경을 커밋하고 main에 일반 푸시했다. 구현 커밋 7ef257e와 복구 병합 0f13b8a는 기존 원격 이력을 유지한다. 복구 후 원격 트리의 177개 파일과 backend/frontend/scanner/평가 데이터/Compose 파일의 존재를 확인했다. .env·사용자 데이터·가상환경·IDE 설정은 포함하지 않았다.

첫 GitHub Actions 실행에서 프런트엔드와 Compose AMD64/ARM64 검증은 통과했으나 다음 두 오류가 발견되어 후속 수정했다. 관련 요구사항은 FR-003(SAST), FR-007(결과 UI), FR-010(읽기 전용 격리), FR-012(코드 근거 보고)의 기존 구현이다.

- Windows 러너의 임시 경로가 짧은 이름(RUNNER~1)과 긴 이름으로 혼용되어 업로드 파일 조회 시 relative_to가 실패했다. backend/app/main.py의 프로젝트 소스와 backend/app/finding_context.py의 근거 조회 루트를 resolve로 통일했다.
- Linux 수동 실행의 ZIP 임시 폴더는 0700이므로 비루트 Semgrep가 읽지 못했다. backend/app/scanner_input.py는 볼륨/직접 마운트 모두 현재 입력과 규칙만 임시 복사하고, 복사본 디렉터리 0755·파일 0644 및 읽기 전용 마운트를 적용한다. 원본 권한은 변경하지 않고 종료 시 복사본을 삭제한다. 기존 비루트/네트워크 차단/자원 제한은 유지한다.
- backend/tests/test_finding_context.py와 test_scanner_input.py에 상대 경로 정규화, 원본 권한 보존, 복사본 권한 및 정리 회귀 검증을 추가했다. 골든 정답과 분석 대상 코드는 변경하지 않았다.

후속 로컬 검증: .venv/Scripts/python.exe scripts/check_project.py에서 pytest 95 passed / Windows symlink 권한 1 skipped, Ruff 및 mypy(19개 파일) 통과. scripts/smoke_api.py에서 실제 API·격리 Semgrep로 안전/취약/ZIP 입력, 단일 에이전트 호출 순서, 내보내기 승인 및 검사 취소/컨테이너 정리를 확인했다. 모델은 테스트 대역이며 실제 모델 성능이나 비용 검증이 아니다. 기존 Starlette/httpx deprecation 경고는 남아 있다.

다음 최소 확인: 후속 커밋에 대한 GitHub Actions의 운영체제별 Python·Compose·API smoke 결과 확인. 실제 모델 성능 평가는 이번 범위에 포함하지 않는다.
