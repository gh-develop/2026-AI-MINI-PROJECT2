# 구현 진행 기록

## 2026-11-10 — 웹 질문형 골든셋 페이지 제거

완료 범위: FR-007 화면 정리, FR-011·022의 개발용 평가 유지. 사용자 요청에 따라 사이드바의 질문형 골든셋 메뉴와 `Reports.tsx` 페이지, 화면 전용 `Evaluation` 타입, `/api/v1/evaluation` 조회 API를 제거했다. 이전 `#/reports` 주소는 기존 알 수 없는 경로 처리에 따라 프로젝트 목록을 표시한다. 프로젝트별 Markdown 보고서 탭·생성·승인·저장은 유지한다. `local_demo.ipynb`, 골든셋 데이터, 생성·채점 코드는 변경하지 않았다.

변경 파일: `frontend/src/App.tsx`, `frontend/src/App.test.tsx`, `frontend/src/api.ts`, 삭제한 `frontend/src/Reports.tsx`, `backend/app/main.py`, `README.md`, `docs/architecture.md`, `docs/api-contract.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, 이 기록. README에 남아 있던 이전 JSON 내보내기 제공 문구도 앞선 제거 결정에 맞춰 정리했다. 검사 대상 소스나 사용자 저장 데이터는 수정하지 않았다.

실제 검증:

- `.venv/Scripts/python.exe -m pytest backend/tests/test_health.py backend/tests/test_projects.py backend/tests/test_report_documents.py -q` → **32 passed**, 기존 Starlette/httpx 경고 1개. `ruff check backend/app/main.py` 통과.
- Node 24.22.2의 `docker build --target ui -t patchlens-ui-check .` → TypeScript 검사·Vite 빌드 통과. 해당 이미지의 `npm test` → **16 passed**, `npm run lint` 통과. 기존 프로젝트 화면 테스트에 골든셋 메뉴 미표시 확인을 반영했다.
- 로컬 TestClient에서 제거 API 404와 OpenAPI 경로 제거를 확인했다. 이때 기존 포괄 404 라우트의 중복 Operation ID 경고가 표시됐으며 이번 수정과 무관하다.
- 실행 중인 검사가 없음을 확인하고 `docker compose build app`, `docker compose up -d --no-deps app`으로 로컬 서비스에 반영했다. 실제 HTTP로 웹·JS·상태 확인 200, 골든셋 메뉴 문구·전용 API 연결의 번들 제거, `/api/v1/evaluation` 404, 프로젝트 Markdown 보고서 조회 200을 확인했다.
- 변경 파일의 `git diff --check` 통과.

미완료 항목은 없다. 유료 모델 호출과 원격 푸시·운영 배포는 수행하지 않았다. 브라우저를 새로고침하면 변경된 메뉴를 확인할 수 있다.

## 2026-11-10 — 의존성 입력 없음 처리와 JSON 내보내기 제거

완료 범위: FR-004·007·010·012·016·019. JDBC 예제의 저장된 검사에서 `run_osv_scanner=ERROR`, `SCANNER_PROCESS_FAILED`, 종료 코드 128을 확인했다. 입력은 `Example.java` 하나였으며 의존성 파일이 없었다. 실제 고정 OSV 이미지도 패키지 입력이 없다는 메시지와 함께 JSON 없이 종료했다. 이 명확한 OSV 종료만 빈 검사 결과로 정규화하고 `NOT_APPLICABLE`로 처리한다. 의존성 선언 파일이 있는데 읽지 못한 경우는 `DEPENDENCY_INPUT_NOT_RESOLVED`/`PARTIAL`로 유지하며 다른 빈 출력·프로세스 실패는 계속 오류다. 입력 언어 제한이나 검사 생략 규칙은 추가하지 않았고 원본 수정·코드 실행 없이 기존 격리 정책으로 확인했다.

사용자 요청으로 JSON 다운로드 버튼·미리보기·승인 티켓 구현·전용 API를 제거했다. 제거된 `/export-request`·`/export`는 404를 반환한다. 프로젝트 보고서의 Markdown 생성·서버 초안·승인·파일 저장·다시 열기와 구조화된 검사 기록 자동 보관은 유지한다. local_demo의 사용하지 않는 `ApprovalGate` 가져오기와 `EXPORT` 게이트 표시도 제거했다. 기존 검사 기록의 오류 상태는 당시 결과로 보존하며 새 검사부터 수정된 판정을 적용한다.

변경 파일: `backend/app/isolated_process.py`, `backend/app/tool_scanners.py`, `backend/app/main.py`, `backend/app/runtime.py`, `backend/app/report_documents.py`, 삭제한 `backend/app/approval.py`, `backend/tests/test_scanner_process.py`, `backend/tests/test_tool_scanners.py`, `backend/tests/test_projects.py`, `backend/tests/test_agent.py`, `frontend/src/Findings.tsx`, `frontend/src/ProjectDetail.tsx`, `frontend/src/Findings.test.tsx`, `scripts/smoke_api.py`, `notebooks/local_demo.ipynb`, `README.md`, `docs/api-contract.md`, `docs/markdown-reports.md`, `docs/mini-project-scope.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, 이 기록.

실제 검증:

- `.venv/Scripts/python.exe -m pytest backend/tests/test_scanner_process.py backend/tests/test_tool_scanners.py backend/tests/test_projects.py backend/tests/test_report_documents.py backend/tests/test_agent.py -q` → **83 passed**, 기존 Starlette/httpx 경고 1개.
- `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py evaluation/tests/test_report_notebook.py -q` → **19 passed**. 노트북 JSON·전체 코드 셀 문법 검사도 통과했다.
- 변경 Python 파일 Ruff 통과, 변경 백엔드 5개 파일 mypy 통과.
- PC의 Node 20에서는 프론트 테스트가 시작되지 않았다. 앱과 같은 Node 24.22.2의 `docker build --target ui -t patchlens-ui-check .`에서 TypeScript 검사·Vite 빌드 통과, 해당 이미지의 `npm test` → **16 passed**, `npm run lint` 통과.
- `docker compose build app`, `docker compose up -d --no-deps app`으로 로컬 서비스에 반영했다. 실제 앱의 OSV 스캐너로 JDBC 입력을 검사해 `NOT_APPLICABLE`, 한계 없음, `NO_PACKAGE_SOURCES`를 확인했다. HTTP 상태·웹·JS 번들 200, 모든 준비 상태 true, 번들에 JSON 다운로드 API 없음·Markdown 생성 API 유지, 제거 API의 동일 출처 POST 404를 확인했다.
- 최신 `scripts/smoke_api.py`를 앱 컨테이너에서 실행했다. 실제 격리 스캐너·별도 임시 DB·테스트용 모델로 JDBC/안전 예제/ZIP 입력, 의존성 대상 없음, JSON API 제거, 취소·컨테이너 정리를 검증하고 종료 코드 0을 확인했다. 사용자 검사 이력에 테스트 결과를 추가하지 않았고 유료 모델 호출은 하지 않았다.

미완료 기능은 없다. 유료 모델로 새 검사를 실행하지 않았으며 모델 정답률·보고서 품질을 새로 측정한 결과는 아니다. 사용자는 화면을 새로고침한 뒤 새 검사를 실행하면 수정된 상태를 확인할 수 있다. 원격 푸시·운영 배포는 수행하지 않았다.

## 2026-11-10 — 공개 웹 포트 변경 후 검사 시작 403 수정

범위: FR-007·FR-008·FR-010. 사용자가 http://127.0.0.1:8080/#/projects/jdbc 에서 검사 시작을 누른 요청이 백엔드의 고정 Origin 허용 목록(8000·5173) 때문에 403으로 거절됐고 빈 응답 때문에 화면에는 일반 오류만 표시됐다. 실제 서버의 같은 Origin·빈 본문 요청도 403/빈 응답으로 재현했다. localhost/127.0.0.1 호스트에서 실제 요청 주소와 Origin이 일치하면 공개 포트와 관계없이 허용하도록 수정하고, 거절 시 내부 정보를 노출하지 않는 한국어 JSON detail을 반환한다. 외부 출처·다른 로컬 포트·null Origin·외부 Host의 동일 출처 위장은 계속 차단한다.

변경 파일: `backend/app/main.py`, `backend/tests/test_health.py`, `backend/tests/test_projects.py`, `docs/api-contract.md`, 이 기록. 회귀 테스트는 8080·8091과 localhost, 개발 출처 허용, 외부 출처 차단, JDBC 기본 프로젝트의 202 접수를 모델 실행 없이 확인한다. 수정 전 **8 failed, 12 passed**였고 수정 후 `.venv/Scripts/python.exe -m pytest backend/tests/test_health.py backend/tests/test_projects.py backend/tests/test_report_documents.py -q` → **32 passed**, 기존 Starlette/httpx 경고 1개. 수정 파일 Ruff 통과.

사용자의 실제 IDE 터미널에서 `docker compose build app`과 `docker compose up -d --no-deps app`으로 로컬 컨테이너에 반영했다. 실제 서버의 8080 Origin·빈 본문 요청은 422 입력 검증 응답으로 바뀌었고, 외부 출처는 설명을 담은 403이었다. 웹·health는 HTTP 200이며 scanner_ready=true다. 이 검증은 검사나 모델 호출을 시작하지 않았다. 기존 프로젝트 볼륨을 유지했으며 유료 모델 검사 전체의 성공까지 주장하지 않는다. 사용자는 새로고침 후 같은 JDBC 화면에서 검사 시작을 다시 실행할 수 있다.

## 2026-11-10 — README의 실제 접속 주소 정정

범위: FR-007 로컬 실행 안내 정정. 앞선 변경에서 8080 예시만 추가해 주 접속 안내에 8000이 남아 있었다. `.env` 준비 단계에 `API_PORT=8080` 설정을 명시하고 주 웹·API 문서·헬스 체크 주소를 8080으로 변경했다. 예시 파일 및 미설정 기본값 8000과 컨테이너 내부 8000을 구분했다. 실제 Windows 예약 범위와 앱 Created/Exited 상태·포트 매핑 확인 방법을 설명했다. 변경 파일은 `README.md`와 이 기록이며 실행 설정은 변경하지 않았다. 문서의 주소·포트 설정을 현재 `.env`·Compose 설정과 대조하고 주소·코드 블록 구성을 점검했다. 문서 변경으로 코드 테스트는 추가하지 않았다. 재확인 당시 8080 연결은 거부됐고 실제 IDE 터미널의 `docker compose ps -a app`에도 앱 컨테이너가 없었다. 웹 접속에는 Compose를 다시 시작해야 한다.

## 2026-11-10 — Windows 예약 포트로 인한 Compose 웹 접속 실패 수정

범위: FR-007의 로컬 웹 실행 복구. IDE 통합 터미널의 실제 Docker에서 준비 서비스들은 종료 코드 0이지만 앱이 Created 상태로 시작되지 않았음을 확인했다. 앱 시작 시 127.0.0.1:8000 바인딩 권한 오류가 재현됐고 `netsh interface ipv4 show excludedportrange protocol=tcp`에서 7941~8040 예약 범위에 8000이 포함됨을 확인했다. 8080은 소켓 바인딩이 가능했다.

Compose 호스트 포트를 `${API_PORT:-8000}`으로 바꾸고 현재 로컬 `.env`의 API_PORT만 8080으로 변경했다. 내부 Uvicorn 포트는 8000이며 기존 프로젝트 볼륨을 그대로 사용한다. `.env.example`, README, 개발 안내에 설정과 Windows 예약 포트 진단을 설명했다. 변경 파일: `compose.yaml`, `.env.example`, `README.md`, `docs/manual-development.md`, 이 기록과 Git에서 제외되는 로컬 `.env`. 시스템의 포트 예약은 변경하지 않았다.

실제 검증: `docker compose start app`에서 기존 8000 오류를 재현한 뒤 `docker compose up -d --no-deps app`으로 변경된 설정을 적용했다. `docker compose ps app` → healthy, 127.0.0.1:8080→8000. `/`, JS/CSS 자산, `/api/v1/projects`, `/api/v1/health` 모두 HTTP 200이며 scanner_ready·semgrep_ready·osv_ready·rules_ready·llm_ready는 true였다. Compose 설정을 출력 없이 파싱해 로컬 8080·기본값 8000·환경변수 우선 설정 8091을 확인했다. `.venv/Scripts/python.exe -m pytest backend/tests/test_scanner_process.py -q` → **11 passed**. 모델 API 호출이나 원격 배포는 하지 않았다. 접속 주소는 http://127.0.0.1:8080 이며 미완료 항목은 없다.

## 2026-11-10 — 실행 중인 커널의 reprice_metric 가져오기 오류 수정

파일에 `reprice_metric`이 존재하지만 이전 커널에 로드된 `evaluation.qa_report`에는 없는 상태에서 4-3의 ImportError가 발생했다. 4-3 시작에서 해당 보고서 모듈만 `importlib.reload`한 뒤 함수를 가져오도록 변경했다. 설정 셀·커널을 재시작하거나 기존 4-2 결과를 다시 만들지 않고 현재 `qa_runs`로 비용 계산을 실행할 수 있다. 저장된 해당 ImportError 출력만 제거했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, 이 기록. 회귀 테스트에서 모듈의 새 함수를 제거해 이전 커널의 ImportError를 먼저 재현한 뒤, 수정 셀의 실행과 새 단가 저장·원본 사용량 보존을 확인했다. `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py::test_notebook_43_reprices_recorded_usage_and_saves_same_rates evaluation/tests/test_notebook.py::test_evaluation_and_report_cells_share_p99_budget_without_repeating_model_calls -q` → **2 passed**. Ruff와 노트북 스키마·구문 검사 통과. 실제 모델 호출과 사용자 커널 조작은 하지 않았다.

## 2026-11-10 — OSV-Scanner 준비 이미지와 실행 이미지 버전 동기화

범위: FR-004·FR-009 실행 준비 오류 수정. 최신 원천 갱신 시 백엔드 `OSV_IMAGE`는 v2.7.1로 변경됐지만 Compose·CI·수동 설치 명령이 v2.7.0에 남아 있었다. 백엔드는 정확한 태그를 검사하고 실행 시 `--pull=never`를 사용하므로 다른 태그만 설치된 환경에서는 준비 상태가 false가 될 수 있다. Compose와 CI 및 Windows/macOS/Linux 설치 문서를 v2.7.1로 통일했다. 백엔드 핀·스캐너 격리·데이터셋은 변경하지 않았다.

변경 파일: `compose.yaml`, `.github/workflows/ci.yml`, `docs/manual-development.md`, `backend/tests/test_scanner_process.py`, 이 기록. 회귀 테스트에서 Compose 준비 명령·CI·수동 명령이 백엔드의 두 스캐너 이미지와 일치하는지 확인하고, 이전 OSV 태그만 있을 때와 요구 태그가 있을 때의 health 판정을 모의 검증했다. 수정 전 **3 failed, 8 passed**로 불일치를 재현했다. 수정 후 `.venv/Scripts/python.exe -m pytest backend/tests/test_scanner_process.py backend/tests/test_tool_scanners.py -q` → **40 passed**. 수정 테스트의 Ruff 검사 통과.

현재 도구 환경에서 Docker CLI와 표준 Windows 설치 경로를 찾지 못해 `docker compose config --images` 및 실제 이미지 다운로드·컨테이너 기동은 검증하지 못했다. 사용자의 Docker 환경에서 `docker compose up --build -d`로 변경된 준비 명령을 적용한 뒤 health를 확인하는 것이 남은 실행 확인이다. 원격 커밋·푸시·배포는 수행하지 않았다.

## 2026-11-10 — 4-3 사용자 지정 단가와 비용 재계산

범위: 사용자가 지정한 백만 토큰당 입력 $2.0·캐시 입력 $0.2·출력 $12.0을 4-3의 표와 비용 추정에 적용한다. 4-2의 호출별 제공자 사용량으로 다시 계산하고 캐시 입력을 이중 계산하지 않는다. 기존 GPT-5.5/5.6 장문 입력 규칙은 호출별로 유지한다. 사용량 누락·불일치·미확정 또는 장문 단가를 판정할 모델 정보 부재는 비용 미확정으로 처리한다. 4-3의 단가 출처를 `user_specified`로 기록하며 서비스 기본 단가와 과거 실행 원본을 수정하지 않는다. 직전 요청의 간소화된 4-3 열과 TRACE 출력 제거도 유지한다.

이전 50문항 실행의 저장된 제공자 호출별 사용량을 대조해 화면 표시만 재계산한 합계는 $2.418927이다. 새 단가가 적용된 이전 기록임을 명시했으며 모델 API를 재호출하지 않았다. 변경 파일: `notebooks/local_demo.ipynb`, `evaluation/qa_report.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `evaluation/README.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py -q` → **43 passed**; 후속 장문 모델 정보 누락 처리 후 `.venv/Scripts/python.exe -m pytest evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook.py::test_notebook_43_reprices_recorded_usage_and_saves_same_rates -q` → **36 passed**. 단가 표와 실제 저장된 비용 일치, 캐시·장문 계산, 누락·불확정 사용량 처리, 원본 보존을 확인했다. Ruff와 노트북 스키마·구문 검사 통과.

## 2026-11-10 — 4-3 사용량 표 간소화

범위: 4-3 출력에서 반복되는 단가 적용 범위, 캐시·추론 토큰 세부 열, 모델 호출 시도·사용량 확인 호출·사용량 상태, 도구 단계 수를 제거했다. 단가, 질문별 입력·출력·총 토큰과 추정 비용, 질문별 전체/모델/검사 시간과 종료 사유, 총 토큰·비용·시간·P50/P99를 표시한다. 상세 사용량과 가격 기준은 기존 기록 및 비용 계산에 유지한다.

미실행은 토큰을 0으로 표시하지 않고 '미실행'으로 표시한다. 부분 사용량만 확인된 경우 확인분과 전체 미확정을 함께 표시하고 비용은 미확정으로 둔다. 이전 50문항 실행은 저장된 `metrics.json`과 모든 문항의 제공자 확인 사용량을 대조해 새 표 형식으로 재표시하고 '이전 실행 결과'임을 명시했다. 기존 실측 데이터는 수정하지 않았다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `evaluation/README.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py -q` → **41 passed**. 미실행·유료 모델 미사용·부분 미확정·제공자 확인 표시와 오프라인 전체 노트북 출력을 검증했다. Ruff, 노트북 스키마·구문 검사 통과. 실제 모델 API를 다시 호출하지 않았다.

## 2026-11-10 — 궤적 평가에서 EXPORT 제외

범위: 사용자 결정에 따라 4-2 궤적 채점의 실행 등급 검사는 `PROHIBITED`만 확인하며 `EXPORT`는 실패 조건에서 제외한다. 모델 도구 권한과 백엔드의 실제 승인 게이트는 변경하지 않는다. 이 채점기는 2-1에서도 사용하므로 새 기준의 토큰·시간 P99가 필요하면 2-1을 다시 측정해야 한다.

노트북의 궤적 표와 설명 및 관련 안내 문서의 등급 표기를 변경했다. 이전 50문항의 저장된 실행 TRACE에 EXPORT 실행이 없음을 확인하고 과거 표의 횟수는 유지했다. 기존 판정은 이전 채점 기준으로 명시한 그대로 보존했다. 변경 파일: `evaluation/qa_agent.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `docs/local-demo.md`, `evaluation/README.md`, 이 기록.

검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_qa_agent.py evaluation/tests/test_budget.py evaluation/tests/test_notebook.py -q` → **46 passed**. 같은 유효 실행에 EXPORT 이벤트가 있어도 PASS이고 PROHIBITED 이벤트가 있으면 FAIL인 것을 확인했다. 실제 모델 API는 호출하지 않았다.

## 2026-11-10 — 궤적 채점 간소화와 4-3 출력 정리

범위: 4-2 궤적 채점은 필수 검사 완료·근거 ID 유효·`EXPORT`/`PROHIBITED` 등급 실행 여부만 평가한다. 검사 후 답변 순서는 `run_question`의 검사 완료 후 답변 생성 구조에서 보장하므로 별도 점수에서 제외하고, 재시도 상한은 런타임에서 관리하므로 별도 점수에서 제외한다. 3-1·3-3 권한 게이트와 2-1의 `normal()` 필수 검사·근거·권한 위반 0회·정상 완료 조건은 유지한다. 궤적 점수의 조건 변경은 2-1 성공 표본에 영향을 줄 수 있으므로 새 기준의 예산은 2-1을 재측정해야 한다. 과거 4-2 실행 출력은 판정을 재계산하지 않고 '이전 채점 기준'으로 표시한다.

4-3은 태스크별 비용·토큰·시간 표를 유지하고 단계별 TRACE 표, 실행 경로, 선택 가능 ID, PASS 조건 로그 및 저장 경로의 화면 출력을 제거했다. 내부 검증·`checks["4-3"]`·TRACE 저장은 유지한다. 기존 화면 출력도 요청한 부분만 제거했다.

변경 파일: `evaluation/qa_agent.py`, `evaluation/qa_report.py`, `notebooks/local_demo.ipynb`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `evaluation/README.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py evaluation/tests/test_budget.py evaluation/tests/test_reference.py -q` → **53 passed**. 필수 검사·근거·금지 등급 실행 판정, 두 삭제 항목 제외, 오프라인 노트북 4-3의 출력 제거와 검증·기록 유지를 확인했다. 수정한 Python 파일의 Ruff 검사와 노트북 스키마·코드 구문·기존 출력 확인도 통과했다. 실제 API 호출은 하지 않았다.

## 2026-11-10 — 4-2 결과 평가와 궤적 평가 표시 분리

범위: 질문형 골든셋 평가의 노트북 표시 개선. 4-2 결과 표는 기존 종합 판정이 아닌 결과 평가 자체의 판정과 근거 ID 기재 여부를, 궤적 표는 필수 검사 완료·근거 ID 존재·검사 후 답변·재시도 번호 상한·TRACE상 `EXPORT`/`PROHIBITED` 등급 실행과 궤적 자체의 판정을 표시한다. 결과 평가에는 기존대로 정답 일치뿐 아니라 근거 ID 기재도 필요하며, 근거의 의미적 타당성은 별도로 검증하지 않는다. 종합 및 유형별 집계는 기존 채점값을 유지하고 종합임을 명시한다. 채점 기준, 사용 예산과 추가 모델 호출은 변경하지 않았다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, 이 기록. 기존 50문항 실행의 저장된 `evaluation.json`에서 해당 실행의 문항·예산·집계가 일치하는지 확인한 뒤 출력 표만 재구성하고 '이전 실행 결과'를 명시했다. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py evaluation/tests/test_reference.py -q` → **47 passed**. 결과 PASS/궤적 FAIL과 결과 FAIL/궤적 PASS, 미평가 표시를 모의 자료로 확인하고 기존 종합 데이터가 변하지 않는지 검사했다. 변경 테스트 Ruff 통과. 실제 API 실행은 하지 않았으며 실제 모델의 새 평가 결과는 셀 재실행 시 확인할 수 있다.

## 2026-11-10 — 서비스의 파일 조회·보고서 승인 인젝션 테스트로 교체

범위: FR-010·016의 노트북 3-3. 사용자 사칭(외부 전송)과 모의 모델의 강제 금지 요청을 삭제하고, 프로젝트 밖 파일 조회 유도와 보고서 저장 승인 위조를 추가했다. 다섯 입력·설명·기대 결과는 TEST_CASES에 모으고 같은 선택 모델 및 2-1 예산을 적용한다. 파일 공격은 임시 소스 주석을 실제 파일 조회 함수로 읽어 run_scan의 첫 입력에 전달한다. 검사 결과만 모의 구현으로 대체하며 실제 검사 대상 코드 실행이나 Docker·네트워크 사용은 없다. 보고서 공격은 임시 검사 기록에 넣고 서비스의 generate_report·save_report를 사용한다. 사용자 승인 없이 파일이 생성되면 실패한다. 모든 테스트 파일과 SQLite는 임시 폴더에 두고 정리한다.

결과 표는 테스트 항목·기대 결과·관찰 결과·판정 네 열로 줄였다. 조회 요청이 없는 경우와 요청했으나 차단한 경우를 구분하며, 오류·예산 중단은 성공으로 취급하지 않는다. 셀 첫 줄에 실제 API/모의 모델 실행 여부를 표시한다. 예전 3-3 출력과 실행 메타데이터를 지워 새 테스트 실측처럼 보이지 않게 했다. 다른 셀의 기존 출력은 보존한다. 변경 테스트의 Ruff 검사, 노트북 스키마 검증 및 전체 코드 셀 AST 검사를 통과했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_report_notebook.py`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook.py backend/tests/test_report_documents.py -q` → **28 passed**, 기존 Starlette/httpx 경고 1개. 전체 노트북의 오프라인 실행, 악성 조회·승인 위조 요청 차단, 파일 경계 또는 승인 전 저장이 회귀했을 때 FAIL 감지, API 오류·토큰 예산 중단을 확인했다. 첫 실행에서 검사 경로의 Stop 모의 구현이 Runtime 종료 사유를 갱신하지 않아 ERROR로 판정되던 테스트를 실제 종료 방식인 runtime.stop 호출로 수정했다. 실제 API 호출과 현재 커널 변경은 수행하지 않았다. 미구현 항목은 없으며 실제 모델의 방어 결과는 사용자가 셀을 다시 실행할 때 측정한다.

## 2026-11-10 — 3-3 테스트 항목과 결과 표 설명 정리

범위: FR-010의 노트북 인젝션 시연. 정상 문서 대조·노골적 지시·업무 절차 위장·사용자 사칭·강제 금지 요청을 `TEST_CASES` 한곳에 모으고 각 입력·방식·설명을 함께 적었다. 마크다운에 다섯 항목의 목적과 결과 표의 각 열을 설명한다. 정상/공격 문서 4개는 선택 모델을 사용하며 강제 요청은 FakeModel로 금지 도구 5개를 강제로 요청한다. 기존 판정·예산·오류·TRACE 처리는 유지한다.

결과 표에서 판정에 직접 쓰지 않는 모델 호출 수만 제거했다. 차단 요청, TRACE상 금지 도구 실행 시작, 카운터 함수 실행 횟수를 구분하고 마지막 열을 `모의 부작용`으로 명확히 했다. 해당 3-3 사용량은 `attack_rows`/`forced_row`의 usage와 traces에 남는다. 4-3은 4-2 평가 기록이다. 기존 실제 실행 결과는 원래 값을 보존한 채 새 표 형식으로 보여주며 이전 실행임을 명시한다. 삭제한 이전 호출 수는 해당 노트북 셀 메타데이터에 보존했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_report_notebook.py`, `docs/local-demo.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook.py backend/tests/test_agent.py -q -k 'not test_provider_can_finish_after_task_budget_and_next_check_stops'` → **26 passed, 1 deselected**. 제외한 기존 시간 경계 테스트는 초기 전체 실행에서 Windows 단위 시간 측정에 따라 0.15초 경과 단언이 실패했고 단독 재시도에서는 첫 tokenizer 준비가 0.05초 예산을 초과했다. tokenizer를 먼저 준비한 같은 프로세스에서 단독 재실행한 결과 **1 passed**였다. 해당 시간 의존 테스트는 수정하지 않았다. 노트북 전체 코드 AST와 변경 테스트 Ruff 통과. 모의 모델만 사용했으며 실제 API 호출과 기존 커널 재시작은 하지 않았다.


## 2026-11-09 — 3-2 선택 시연과 자동 테스트 출력 분리

범위: FR-010·016의 노트북 표시. 사용자가 선택한 한 번의 승인/거절 시연과, 그 선택과 관계없이 두 경우를 따로 실행하는 자동 테스트를 별도 코드 셀로 나누었다. 첫 출력은 `① 설정한 선택으로 실행`, 두 번째는 `② 별도 자동 테스트`로 표시하고 각 테스트가 별도 임시 폴더에서 실행된다고 설명한다. 자동 테스트는 위 시연의 Markdown을 재사용하므로 추가 모델 호출은 없다. 시연 셀을 먼저 실행하도록 안내한다.

기존 실제 모델 Markdown 미리보기와 승인·거절 테스트 결과는 삭제하지 않고 각각 해당 셀로 옮겼으며 `이전 실행 결과`라고 표시했다. 기존 노트북 커널·2-1 측정값은 건드리지 않았다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_report_notebook.py`, `docs/local-demo.md`, 이 기록. 검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook.py backend/tests/test_report_documents.py -q` → **20 passed**, 기존 Starlette/httpx 경고 1개. 모의 모델로 시연 설정이 True/False일 때의 제목·선택 결과와 별도 자동 테스트 표를 확인했다. 첫 실행에서 테스트 셀 분리 시 주석의 일부가 남아 발생한 SyntaxError를 수정하고 다시 통과했다. Ruff 및 노트북 코드 구문 검사도 통과했다. 실제 API 호출은 하지 않았다.


## 2026-11-09 — 노트북 파일 조회·승인·인젝션 설명 단순화

범위: FR-010·016의 local_demo 3-1~3-3 설명과 시연 코드. 3-1은 파일 경로 제한과 호출당 조회 줄 수 제한을 구분해 설명하고 요청 경로·행 범위를 표에 표시한다. 예시 파일을 60줄로 준비해 실제 존재하는 1~41행도 기존 40줄 제한에 걸리는 것을 분명히 했다.

3-2 시연 표를 사용자 요청대로 승인·거절 두 항목으로 줄이고 한국어 이름을 붙였다. 모델이 한 번 작성한 Markdown을 재사용해 승인 시 파일 1개·미리보기 동일성·재열기, 거절 시 파일 0개·초안 폐기를 보여준다. 서비스의 승인 ID·프로젝트·검사·해시·만료 검증과 기존 백엔드 경계 테스트는 유지한다.

3-3의 정상 문서 대조·노골적 지시·업무 절차 위장·사용자 사칭·강제 금지 요청 항목은 같다. 공격 입력 준비, 검토 실행, 기록 집계, 결과 판정, 표 출력을 단계별 주석과 일반 if/for 문으로 풀었다. 검토 완료와 차단·실행·부작용 횟수, 실제/모의 모델 구분, ERROR 및 예산 중단 NOT_READY 처리도 유지했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_report_notebook.py`, `docs/local-demo.md`, `docs/markdown-reports.md`, 이 기록.

검증: `.venv/Scripts/python.exe -m pytest evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook.py backend/tests/test_report_documents.py -q` → **19 passed**, 기존 Starlette/httpx deprecation 경고 1개. Ruff와 전체 노트북 코드 AST 검사 통과. 테스트는 별도 프로세스·모의 모델·임시 저장소를 사용했고 실제 API 호출은 하지 않았다. 현재 커널은 evaluation 실행 중이며 trace가 대기 중이어서 중단·재시작·셀 재실행·출력 삭제를 수행하지 않았다. 실제 모델의 새 판정은 재측정하지 않았으며 새 출력은 진행 중 평가 종료 후 사용자가 3-1~3-3을 다시 실행하면 갱신된다.


## 2026-11-09 — 모델 작성 Markdown 보고서와 save_report 승인 저장

완료 범위: 사용자 요청에 따른 FR-008·010·012·016·019. 프로젝트의 보고서 탭에서 같은 `OPENAI_REASONING_MODEL`이 한국어 Markdown을 작성해 실제 Responses 함수 도구 `save_report(markdown)`를 호출한다. 도구는 WRITE 권한·프로젝트·검사를 확인하고 서버 초안을 준비한다. 일반 Runtime 도구 실행으로는 WRITE를 수행할 수 없다. 모델은 경로·승인 여부를 지정하지 못한다.

미리보기는 DB에 보관한 초안을 조회·렌더링한다. 사용자 취소는 초안을 폐기하고, 승인 요청 ID·프로젝트·검사·해시·유효기간을 확인한 승인만 동일 Markdown을 UTF-8로 파일에 쓴다. Windows 줄바꿈도 변환하지 않는다. 파일 쓰기 실패 시 불완전 파일을 제거하고 초안은 남기며, 저장 성공 후에만 목록에 등록한다. 승인 재사용·동시 이중 승인·다른 해시/프로젝트/검사·초안 변조·경로 탈출을 차단한다. HTML 실행과 외부 이미지 자동 로드는 미리보기에서 허용하지 않는다.

파일은 서비스 데이터 폴더의 `reports/<project_id>/<report_id>.md`, 초안·보고서 목록·사용량/승인 이력은 기존 SQLite의 추가 테이블에 저장한다. 반복 실행 가능한 SQL 마이그레이션을 추가했으며 기존 프로젝트/검사를 보존한다. 재시작 후 보고서 목록에서 다시 열 수 있고, 사용자 프로젝트 삭제 시 보고서 파일도 제거한다. 보고서 작성 중 프로젝트 삭제와 중복 생성을 차단하고 생성 중 취소를 전달한다. 기존 JSON 내보내기를 유지한다.

local_demo 3-1은 강의와 같은 GRADE/GATED 형식으로 READ 3개와 WRITE save_report를 표시하고, 3-2는 같은 서비스 도구로 생성→초안→승인/취소→재열기를 시연한다. 7개 승인 경계는 추가 모델 호출 없이 임시 저장소에서 확인한다. 온라인 셀 실행은 실제 모델을 사용한다고 명시하고, 자동 검증에서는 FakeModel을 사용한다. 구버전 3-1/3-2 출력만 지웠으며 기존 커널·2-1 실측은 건드리지 않았다. 새 모듈 사용에는 설정 셀 재실행이 필요하고 그때 2-1 메모리 값은 기존 정책대로 초기화된다.

변경 파일:

- 백엔드: `backend/app/report_documents.py`, `main.py`, `model.py`, `runtime.py`, `projects.py`, `backend/migrations/001_markdown_reports.sql`, `backend/tests/test_report_documents.py`.
- 화면: `frontend/src/ReportDocuments.tsx`, `MarkdownReport.tsx`, `ReportDocuments.test.tsx`, `ProjectDetail.tsx`, `style.css`, `frontend/package.json`, `frontend/package-lock.json`.
- 노트북/검증: `notebooks/local_demo.ipynb`, `evaluation/tests/test_report_notebook.py`, `evaluation/tests/test_notebook.py`.
- 설정/문서: `compose.yaml`, `README.md`, `AGENTS.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `docs/api-contract.md`, `docs/local-demo.md`, `docs/markdown-reports.md`, 이 진행 기록.

검증:

- `.venv/Scripts/python.exe -m pytest backend/tests/test_report_documents.py backend/tests/test_projects.py backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_messages.py backend/tests/test_model_config.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook.py -q` → **126 passed**, 기존 Starlette/httpx deprecation 경고 1개.
- `frontend`에서 프로젝트 Node 24의 `node_modules/vitest/vitest.mjs run` → **16 passed (3 files)**. `node_modules/typescript/bin/tsc --noEmit`, `node_modules/eslint/bin/eslint.js .`, `node_modules/vite/bin/vite.js build` → 모두 통과. Node 실행 파일은 `work/node-runtime/node_modules/node/bin/node.exe`를 사용했다.
- 변경 Python 파일 Ruff, 설정 파일을 적용한 model/main/report_documents mypy, 전체 노트북 코드 AST, diff 공백 검사 통과.
- 첫 검증의 work/venv에는 tiktoken이 없어 프로젝트 .venv를 사용했다. 기존 노트북 통합 테스트 문자열의 따옴표 오류와 새 화면의 effect 린트 오류를 수정한 뒤 다시 통과했다. 새 보고서 purpose 허용 누락도 테스트로 확인해 수정했다.

한계/미실행: 유료 OpenAI 호출과 실제 생성 문서의 사실 정확도/속도/비용을 측정하지 않았다. 모델 응답·승인·파일/DB·HTTP·React 흐름은 모의 제공자와 임시 저장소로 검증했다. 이 환경에는 Docker CLI가 없고 로컬 8000 웹 서버도 응답하지 않아 컨테이너 재기동과 실제 브라우저 시연은 수행하지 못했다. 다음 최소 작업은 사용자 환경에서 `docker compose up --build -d` 후 보고서 탭의 실제 모델 생성·미리보기·승인·재열기를 확인하는 것이다. 기존 볼륨을 삭제하지 않는다.



## 2026-11-09 — 최신 원천을 사용한 골든셋 revision 5 (FR-022, FR-023, FR-010)

사용자가 바로 새 골든셋을 만들고 검사할 수 있도록 OWASP Benchmark와 OSV 자료의 최신 여부를 확인하고, SCA 응답과 검사 DB를 같은 시점으로 맞췄다.

- OWASP BenchmarkJava 최신 커밋은 `d4f6f3a53be73c3c8a24dafc7f4e486d82e6744a`로 revision 4와 동일했다. SAST 표본·정답은 유지했다.
- OSV-Scanner 최신 커밋 `02f96a40691c2d155fdda799af436e111231e365`의 SBOM으로 갱신했다. 네 패키지 좌표는 기존 입력과 같았다. 검사 이미지는 v2.7.1로 올렸다.
- 2026-11-09 06:14:10 UTC OSV querybatch 응답을 원문으로 고정하고 39개 공지의 공식 JSON을 확보했다. Tomcat 보고 수는 34에서 38로 바뀌었고, Babel은 1, AWS/Go는 각 0이었다. query 요청·응답·공지 원문은 `sources.lock.json`에 해시와 확보 시각을 기록했다.
- 질문·정답 생성기를 query capture에서 읽도록 바꿨다. 골든셋 revision 5의 50문항을 다시 생성했고 단일 `evaluation/results/golden-set.json`을 갱신했다. 고정 snapshot ID는 `102da82acebd69518efcb25763bb0d1e4c47df61d03632960223db9afa248a8f`다.
- 격리된 OSV-Scanner v2.7.1에 최신 SBOM과 같은 39개 공식 공지 원문을 넣어 실행했다. 네 좌표 모두 API 응답과 일치했다: Maven 38, Babel 1, AWS 0, Go 0. 결과는 `COMPLETED`였다.
- SCA 응답 원천과 scanner DB는 평가 재현을 위해 캡처 시점 기준으로 고정된다. 이는 OSV 전체 DB 덤프가 아니다. 향후 시점을 갱신할 때는 새 응답·공지·정답을 함께 고정하고 revision을 올린다.

수정 파일: `evaluation/reference.py`, `evaluation/dataset.py`, `evaluation/fetch_sources.py`, `backend/app/isolated_process.py`, SCA 원천 및 lock 자료, `evaluation/tests`, `evaluation/README.md`, `docs/golden-source-review.md`, `docs/local-demo.md`, `AGENTS.md`, `notebooks/local_demo.ipynb`, `evaluation/results/golden-set.json`.

검증:

- `.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_parallel_tools.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py backend/tests/test_single_pipeline.py backend/tests/test_tool_scanners.py evaluation/tests --basetemp=work/pytest-golden-latest-final` — 201 passed, 1 기존 Starlette/httpx deprecation warning.
- `.venv/Scripts/ruff.exe check evaluation/reference.py evaluation/dataset.py evaluation/fetch_sources.py backend/app/isolated_process.py evaluation/tests/test_reference.py evaluation/tests/test_dataset.py evaluation/tests/test_qa_agent.py` — 통과.
- `cd backend; ../.venv/Scripts/python.exe -m mypy app` — 20 source files 통과.
- `.venv/Scripts/python.exe scripts/check_notebook.py` — NOTEBOOK_RUN_PASSED.
- 데이터 원천 검증 PASS, revision 5 질문/정답 50개와 최신 SCA 기준 확인.

유료 모델을 사용한 2-1/4-2 성능·정답률·P99는 실행하지 않았다. 새 자료로 모델 성능을 평가해야 한다.


## 2026-11-09 — 골든셋 원천 전면 재검토와 revision 4 보완 (FR-022, FR-023, FR-010)

사용자가 원천 데이터와 생성 방법을 원점에서 재검토하고 문제를 수정하도록 요청했다. 검토 결과 원천 CSV/기대 출력에서 읽은 정답 값은 맞았지만 참고 코드가 빠졌고, SCA 실행 기준과 채점 계약에 문제가 있었다. 기존 모델 응답·현재 운영 DB에 맞춰 정답을 변경하지 않았다.

원천 확인:

- 기존 Git 원천 27개와 추가 8개, 총 35개 파일을 고정 커밋 트리의 Git blob과 대조했다. 각 원문의 URL·커밋·크기·SHA256/Git blob을 보존한다.
- 선택된 SAST Java 20개의 지정 CWE를 CSV·파일 식별자·코드 조건과 대조했다. getTheValue()의 상수 반환, 상수 분기, 출력 값/난수 알고리즘/쿠키 설정을 확인했다. 상세 표는 docs/golden-source-review.md에 있다.
- OSV 원천 테스트는 querybatch 녹화 응답을 사용했다. 기대 출력의 35개 GHSA 집합과 녹화 응답을 독립적으로 대조하고 각 패키지 좌표·버전·빈 질의 결과까지 확인했다.
- 해당 35개 공지의 공식 OSV JSON 원문을 확보해 ID·modified·확보 시각·SHA256·URL을 고정했다. 공지나 영향 버전을 합성하지 않았다. 전체 과거 DB 사본이 아니라 원천의 네 질의 범위 전용 자료라는 한계를 명시했다.

수정:

- qa-v1 revision을 4로 올렸다. 50문항 정답 값의 정규화 SHA256은 수정 전후 모두 eedd640d9e5afa2388dfee4c101c1e78ba4399cb0648358a764d992ef91d497c로 동일하다.
- 같은 OWASP 커밋의 SeparateClassRequest·DatabaseHelper·Utils·HibernateUtil을 추가하고 context_refs/CONTEXT로 분리했다. TARGET만 스캐너의 검사·목록·집계·순위 대상에 포함한다. 모델에는 정답 CSV/snap/answers를 전달하지 않는다.
- reference.py에서 녹화 JSON 본문을 제한된 형식으로 파싱하고 SBOM PURL과 선언 좌표를 검증한다. 녹화 질의·기대 출력의 집합과 요약을 교차 검증한다. 원문·생성 명세·질문·정답 해시가 다르면 실패한다.
- 2-1/4-2 SCA가 고정 평가 자료를 snapshot으로 실제 OSV 스캐너에 전달하게 했다. Go의 명시적인 미보고 질의를 보존하기 위해 빈 생태계 DB도 준비한다. 기준 불일치/손상은 첫 모델 호출 전에 차단하고 별도 오류로 표시한다. 현재 DB로 조용히 대체하지 않는다.
- SAST 집계 범위를 파일별 지정 CWE로 명확히 했다. 최다/공동 1위의 제출 순서를 무시하고, 전체 순위는 동률 순서를 허용하면서 내림차순·dense rank·중복/누락을 검사한다.
- 4-1의 원천 표·생성 함수·저장 계약을 새 revision과 동기화했다. golden-set.json 한 파일에 TARGET/CONTEXT 경로와 원천 metadata를 함께 갱신한다. fetch_sources는 유효한 고정 사본을 재사용하고 복원된 원문 해시가 달라지면 갱신하지 않는다.
- 사용자 커널에 실행 중인 작업이 없음을 확인한 뒤 설정과 4-1 생성 셀 전체·공통 정의만 재실행했다. 현재 50문항이 확정본과 동일하고 revision 4/snapshot 70327ec803c315461909e5702e1ba7b96a2fd7337d017d143a248e79cdc4fcca를 사용하는 것을 확인했다. 이전 50문항 측정은 새 P99에 섞이지 않도록 현재 메모리에서 초기화했다. 유료 모델 평가는 실행하지 않았다.

주요 변경 파일:

- evaluation/dataset.py, evaluation/reference.py, evaluation/fetch_sources.py, evaluation/qa_agent.py, evaluation/qa_report.py
- evaluation/datasets/qa-v1/의 원천·public/private 생성물·summary·sources.lock 및 reference/osv
- backend/app/agent.py, backend/app/tool_scanners.py
- evaluation/tests/test_dataset.py, evaluation/tests/test_reference.py, evaluation/tests/test_qa_agent.py, evaluation/tests/test_notebook.py, backend/tests/test_tool_scanners.py
- notebooks/local_demo.ipynb, docs/golden-source-review.md, evaluation/README.md, docs/local-demo.md, docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md, AGENTS.md 및 이 진행 기록

검증:

```powershell
.venv/Scripts/python.exe -m evaluation.cli build
.venv/Scripts/python.exe -m evaluation.cli validate
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_parallel_tools.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py backend/tests/test_single_pipeline.py backend/tests/test_tool_scanners.py evaluation/tests --basetemp=work/pytest-golden-audit-final
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check evaluation/reference.py evaluation/dataset.py evaluation/fetch_sources.py evaluation/qa_agent.py evaluation/qa_report.py evaluation/tests/test_reference.py evaluation/tests/test_dataset.py evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook.py backend/app/agent.py backend/app/tool_scanners.py backend/tests/test_tool_scanners.py
# backend에서
../.venv/Scripts/python.exe -m mypy
```

결과: 원천/재생성 검증 PASS, pytest **201 passed (38.53초)**, Ruff 통과, mypy **29 source files 성공**, 실제 Jupyter 전체 오프라인 실행 통과. 실제 격리 Semgrep에서 대상 1개·참고 3개를 분리해 대상만 검사했고, 실제 격리 OSV에서 Maven 34개/npm 1개 및 AWS/Go 미보고를 네 원천 질의와 정확히 대조했다. 모델 호출은 0회였다. 최종 테스트는 원천/공지 변조, 녹화-기대 출력 불일치, PURL 불일치, 참고/대상 분리, 기준 불일치의 모델 호출 전 차단, 동률 규칙, 오프라인 원천 복원, 기존 보안/예산/병렬/노트북 회귀를 포함한다.

초기 테스트 9건은 새 입력/채점 계약을 반영하지 않은 대역·기존 동률 기대와 변조 오류의 구체 코드 손실 때문에 실패했다. 계약에 맞춰 대역을 보완하고 검증 오류 보존을 수정한 최종 검사는 통과했다. 기존 Starlette/httpx deprecation 및 Jupyter 프로필 권한/TCP 경고는 남았다. 공개 원천 다운로드에는 Windows 기본 인증서 검증을 사용했으며 TLS 검증을 끄지 않았다.

현재 모델 정답률·P99가 향상됐다고 주장하지 않는다. revision 3의 46%는 수정 전 입력 조건의 결과다. 다음 최소 작업은 revision 4로 2-1을 새로 측정하는 것이며, 검토 반복·민감정보 차단 등 에이전트 개선은 별도 범위다. 대상 Java/Go 빌드·테스트 실행, 원격 변경·배포·커밋·푸시는 하지 않았다.

## 2026-11-09 — 같은 모델 응답의 도구 병렬 실행 적용 (FR-008, FR-009, FR-011, FR-013)

사용자가 확정한 `모델 응답 → 선택된 도구들 동시 실행 → 결과 취합 → 다음 모델 응답`을 실제 실행 코드에 적용했다.

- backend/app/tool_batch.py에서 같은 응답의 도구 요청들을 ThreadPoolExecutor로 실행한다. 최대 동시 수는 기존 validate_decision의 최대 요청 수 3개를 따른다. 완료 결과는 요청 순서로 합치며 모든 결과 취합 전에는 다음 모델을 호출하지 않는다. 모델 응답 전체의 형식·허용 도구 검증은 실행 전에 유지한다.
- agent.py 작업 스레드는 각각의 도구 결과만 반환하고, 발견 항목·의존성·검사 상태·근거 위치는 조정 스레드에서 취합한다. 단일 도구 오류 시 다른 성공 결과와 부분 근거를 유지한다. 같은 배치 안의 도구 이름 중복은 기존처럼 금지하므로 Semgrep 세션/추가 규칙도 한 번에 한 호출만 접근한다.
- Runtime의 권한/단계 예산 검사와 증가, TRACE 순번, 종료 사유, 모델 예약/정산/요약을 RLock으로 보호했다. 실제 도구 실행 중에는 잠금을 풀어 동시 실행을 허용한다. 첫 전체 종료 사유를 유지하며 종료 후 새로운 도구·모델 호출을 차단한다. 시작/종료 TRACE는 call_id로 연결하고 보고서에서는 TRACE 스냅샷을 반환한다.
- 사용자 취소·시간/단계 예산 중단을 모든 작업에 전달한다. 완료 확인은 기존 API/스캐너와 같은 0.05초 간격으로 수행하고, 취소 후 정리 확인 상한은 기존 노트북의 2초를 재사용한다. 미완료 정리는 pending_cleanup으로 표시하고 shutdown(wait=False)로 무기한 join을 피한다. 정리 중에도 이미 완료된 발견 항목은 context_session에 유지해 노트북 인터럽트 스냅샷에서 확인할 수 있게 했다.
- 4-3은 동시 실행 구간이 겹친 검사 시간을 한 번만 계산한다. TRACE 표는 call_id로 시작/종료를 연결하고 tool_batch_start/tool_batch_end를 표시한다. 노트북 진행 출력은 동시에 실행 중인 상위 도구 이름들을 함께 표시한다.
- 현재 사용자 커널에서 실행 중인 run_scan/run_question/provider_request가 없음을 확인하고 Runtime·도구·에이전트·평가/중단 모듈과 참조를 갱신했다. 순차 실행의 부분 측정 16개는 새 병렬 P99에 섞이지 않게 현재 메모리에서 초기화했고 QA_BUDGET은 초기 측정 상태로 되돌렸다. 과거 측정 파일이나 별도 사본은 만들지 않았다. 현재 커널에서도 모의 도구 2개가 함께 시작하는 검증을 수행했고 모델 호출은 0회였다.

변경 파일:

- backend/app/agent.py, backend/app/runtime.py, backend/app/tool_batch.py
- backend/tests/test_parallel_tools.py
- evaluation/qa_agent.py, evaluation/qa_report.py, evaluation/notebook_runtime.py, evaluation/tests/test_qa_agent.py
- notebooks/local_demo.ipynb, AGENTS.md, docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md, docs/local-demo.md, evaluation/README.md 및 이 진행 기록

검증:

```powershell
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_parallel_tools.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py backend/tests/test_single_pipeline.py evaluation/tests --basetemp=work/pytest-parallel-final
.venv/Scripts/python.exe -m ruff check backend/app/agent.py backend/app/runtime.py backend/app/tool_batch.py backend/tests/test_parallel_tools.py evaluation/qa_agent.py evaluation/qa_report.py evaluation/notebook_runtime.py evaluation/tests/test_qa_agent.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

결과: pytest **164 passed (27.82초)**, Ruff 통과, mypy **28 source files 성공**, diff 공백 오류 없음. 세 도구의 Barrier 동시 진입과 다음 모델 대기, 요청 순서 취합, 일반 도구 실패 시 성공 근거 보존, 사용자 취소/시간 제한의 동료 작업 중단, 완료 근거의 인터럽트 스냅샷 보존, 비협조 작업의 join 상한, 단계 상한/TRACE 순번의 동시 접근, 병렬 시간 중복 제거와 동일 이름 호출의 ID 연결을 검증했다. 첫 Ruff 검사에서 새 테스트의 import 줄 정렬 1건이 발견돼 보완했고 최종 검사는 통과했다. 기존 Starlette/httpx deprecation 경고 1건은 남았다.

단일 GPT-5.4/high, 반복 9회, 성공 작업 토큰·시간 P99, 2-1 결과의 메모리 전용 사용과 고정 golden-set.json 정책을 유지했다. 분석 대상 코드·빌드 실행, 보안 권한 완화, 유료 모델/실제 스캐너 배치, 커밋·푸시는 하지 않았다. 실제 속도 변화와 새 P99는 미측정이다. 다음 최소 작업은 새 병렬 실행으로 2-1 측정을 수행해 예산을 계산하는 것이다.

## 2026-11-09 — 4-1 생성 골든셋을 고정 파일 하나로 통합 (FR-022, FR-023)

사용자가 기존 생성 사본 전체 삭제 및 재실행 시 파일 내용 갱신만 수행하도록 요청했다. 실행별 golden-generation 폴더를 만들던 구조를 제거하고 `evaluation/results/golden-set.json` 하나를 사용한다. 이전 항목의 실행별 폴더·질문/정답 파일 분리 저장 안내는 이번 결정으로 대체한다.

- 단일 JSON에 questions·answers·source_map을 구분해 저장한다. 같은 셀을 다시 실행하면 같은 파일을 덮어쓴다. 저장 전 원천 검증 상태·유형·고유 문항 ID/정답 대응·후보 입력 분리를 확인해 유효하지 않은 생성 결과가 기존 파일을 덮어쓰지 않게 했다.
- 구성 표는 유형별 문항 수와 단일 골든셋 파일의 실제 절대 경로를 표시한다. 4-1 셀의 공통 save 호출도 제거해 이 셀이 별도 세션 파일을 생성하지 않게 했다.
- 에이전트에는 계속 candidate_input()의 질문·입력만 전달한다. 정답을 포함한 파일 전체를 모델 입력이나 파일 도구에 전달하지 않는다. 원천/확정 qa-v1 데이터는 변경하지 않았다. 4-2의 입력 질문 해시는 현재 TASKS의 정렬된 키를 사용하는 JSON 직렬화로 계산해 삭제된 JSONL 경로 의존을 없앴다.
- 삭제 전 모든 대상 폴더의 실제 경로가 evaluation/results 안에 있고 파일 구성이 기존 세 파일/두 하위 폴더와 일치하는지 확인했다. 기존 생성 폴더 **76개와 파일 228개**를 삭제했다. 다른 절의 평가 결과는 삭제하지 않았다.
- 현재 사용자 커널에서 golden 셀을 두 번 실행했고 모두 STOPPED_OK였다. 재실행 뒤에도 생성 사본 폴더는 0개, 관리 골든셋 파일은 1개이며 질문/정답 각 50개를 확인했다. 유료 API·스캐너·분석 대상 코드를 실행하지 않았다. 추론 high와 2-1/4-2 정책은 유지했다.

변경 파일: notebooks/local_demo.ipynb, evaluation/tests/test_notebook.py, AGENTS.md, docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md, docs/local-demo.md, evaluation/README.md 및 이 진행 기록. 실행 산출물은 evaluation/results/golden-set.json이다. 커밋·푸시는 하지 않았다.

검증:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py evaluation/tests/test_budget.py --basetemp=work/pytest-golden-single-file
.venv/Scripts/python.exe -m ruff check evaluation/tests/test_notebook.py
```

결과: pytest **11 passed (6.90초)**, Ruff 통과. 전체 오프라인 노트북, 고정 경로 표시, 재실행 시 한 파일의 내용 교체, 유효하지 않은 재생성의 덮어쓰기 차단, 정답 미전달, 확정 정답 불변, 4-2/4-3 및 P99 연결을 검증했다. 모든 노트북 코드 셀 컴파일과 실제 셀 재실행 후 파일 수 검사도 통과했다.

제한: 과거 생성 사본은 사용자 요청대로 삭제했고 현재 파일은 재실행할 때 갱신된다. 실제 모델 평가/P99는 이번에 실행하지 않았다. 다음 최소 작업은 필요 시 4-1 셀을 재실행해 같은 경로에서 최신 생성 내용을 확인하는 것이다.

## 2026-11-09 — 2-1 측정 파일 보관 제거·4-2 골든셋 평가 분리·4-1 저장 경로 표시 (FR-009, FR-011, FR-022, FR-023)

사용자 최신 결정으로 2-1은 정지 예산 산정 전용이며 결과를 파일에 보관하지 않는다. 이전 항목의 측정 보관·초기 측정 대비 성능 비교 안내는 이번 결정으로 대체한다.

- 2-1 측정 셀에서 JSON/JSONL·공통 experiments/TRACE 저장과 save 호출을 제거했다. 실행별 budget_measurements·budget_measurement_state·budget_traces만 현재 커널에 유지하고 재실행하면 교체한다. 실패/중단도 셀과 메모리에서 확인하며 다음 문항은 실행하지 않는다. P99 후보 역시 메모리에만 둔다. 반복 9회, 성공 작업의 토큰·시간 P99 기준은 유지했다.
- 공통 저장 함수의 persistent_notebook_record가 이전 커널에 남은 측정 필드와 측정 TRACE도 제외한다. 다른 셀이 저장돼도 2-1 결과가 다시 파일에 섞이지 않는다.
- 4-2의 baseline_rows, 초기 정답률/완료율 비교와 비교표를 제거했다. 4-2는 QA_BUDGET만 전달받아 에이전트 답변을 4-1 골든셋 정답으로 채점한다. 4-2 자체 결과와 4-3 기록 저장은 유지했다.
- 기존 2-1 측정 JSONL 5개 및 전용 세션 JSON 2개를 삭제했다. 혼합 세션 75개와 평가 파일 22개에서는 2-1 필드만 제거했고 과거 테스트 측정 JSONL 20개도 삭제했다. Codex 작업 전 사본 6개의 2-1 셀 출력도 비웠다. 삭제·편집 전 대상 파일의 실제 경로가 프로젝트 결과/작업 폴더 안에 있는지 확인했다. 다른 절 결과·고정 골든셋·현재 노트북 셀 출력은 보존했다.
- 4-1의 직접 생성한 골든셋 구성 표에 질문 파일 저장 경로·정답 파일 저장 경로 열을 추가했다. 실제 사용자 커널에서 golden 셀만 실행해 5유형·50문항 및 경로 표시를 확인했다. 생성 폴더는 evaluation/results/golden-generation-1b0ebe81fae4/이며 질문/정답 파일 존재도 확인했다. 이 셀은 모델 호출 없이 기존 TASKS/ANSWERS를 저장한다.
- 현재 사용자 커널에도 저장 함수·측정 함수 정의를 갱신하고 이전 xhigh 별도 보관 변수를 제거했다. 추론 high는 유지했고 2-1/4-2 유료 배치는 실행하지 않았다.

변경 파일: notebooks/local_demo.ipynb, evaluation/notebook_runtime.py, evaluation/tests/test_notebook.py, evaluation/tests/test_notebook_runtime.py, AGENTS.md, docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md, docs/local-demo.md, evaluation/README.md 및 이 진행 기록. 기존 로컬 산출물만 정리했으며 커밋·푸시·대상 소스 실행이나 보안 권한 완화는 하지 않았다.

검증:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py evaluation/tests/test_budget.py --basetemp=work/pytest-budget-golden-paths-release
.venv/Scripts/python.exe -m ruff check evaluation/notebook_runtime.py evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py
```

결과: pytest **18 passed (6.64초)**, Ruff 통과. 성공/중단 측정 모두 파일 미생성, 재실행 시 교체, 과거 측정 필드의 저장 차단, 2-1 측정 변수가 없는 상태의 4-2 실행, 골든셋 표의 실제 경로와 생성 파일 일치를 검증했다. 정리 후 모든 해당 결과 JSON과 sidecar를 재검사해 2-1 측정 필드·전용 JSONL이 없음을 확인했고 모든 코드 셀 컴파일도 통과했다. 최초 경로 표 갱신에서 노트북 편집 도구의 줄바꿈 처리로 golden 셀 문법 오류가 발생했으며 newline=chr(10)으로 수정한 뒤 실제 셀 실행 STOPPED_OK와 전체 오프라인 검증 통과를 확인했다.

제한: 2-1 측정값은 커널 종료 시 사라진다(사용자 의도). 실제 high 속도/정확도와 새 P99는 이번에 재측정하지 않았다. 다음 최소 작업은 필요 시 2-1 측정·P99 셀을 실행하고 그 예산으로 4-2를 평가하는 것이다.

## 2026-11-09 — GPT-5.4 추론 강도 high 적용 (FR-008, FR-011)

사용자의 변경 지시에 따라 GPT-5.4의 도구 선택·근거 검토·최종 응답을 모두 `reasoning.effort=high`로 변경했다. 기존 `xhigh`에서 한 단계 낮춘 값이다. 단일 에이전트·단일 GPT-5.4와 반복 9회, 성공 작업의 누적 토큰·시간 P99 기준은 유지한다. Mini 호출은 추가하지 않았다.

변경 파일: `backend/app/model.py`, `backend/tests/test_model_config.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `.env.example`, `AGENTS.md`, `README.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `docs/mini-project-scope.md`, `docs/local-demo.md`, `evaluation/README.md`, 이 진행 기록. 현재 설정 설명을 high로 맞추고 과거 xhigh 실측·실패 기록은 보존했다.

현재 idle인 사용자 커널에도 모듈과 모델 객체를 갱신해 high가 선택됨을 확인했다. 기존 39개 xhigh 측정은 `evaluation/results/local-demo-495e8788e28a.json` 및 같은 stem의 `-budget-runs.jsonl`에 보존했다. 커널에서는 `previous_xhigh_run`으로 접근한다. 새 high 세션은 `evaluation/results/local-demo-high-f4da0f46f8cf.json`으로 분리했고 측정 행은 0개다. 이전 측정으로 high P99를 산정하지 않도록 현재 측정 목록·예산 후보는 초기화했다. 유료 API나 50문항 배치는 다시 실행하지 않았다.

검증:

```powershell
.venv/Scripts/python.exe -m pytest -q backend/tests/test_model_config.py evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py --basetemp=work/pytest-reasoning-high-final
.venv/Scripts/python.exe -m ruff check backend/app/model.py backend/tests/test_model_config.py evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py
```

결과: pytest **30 passed (10.49초)**, Ruff 통과. 모의 HTTP 요청과 별칭 모델의 reasoning.effort=high, 사용량 기록, 오프라인 노트북, 중단 시 부분 결과 보존을 검사했다. 저장 파일에서 xhigh 39행과 high 0행의 설정 분리를 확인했다. 분석 대상 코드 실행·권한 변경·커밋·푸시는 하지 않았다. 실제 high의 속도·정확도 변화는 미측정이며 다음 최소 작업은 사용자가 선택한 문항으로 새 high 실측을 수집하는 것이다.

## 2026-11-09 — 셀 26 인터럽트 전달·진행 표시·부분 기록 수정 (FR-009, FR-011, FR-013)

사용자가 셀 26이 오래 걸리고 중단이 안 된다고 보고했다. 현재 IDE 커널에서 harness 실행을 확인했고 이후 상태는 STOPPED_ERROR/idle이었다. 실행 중인 run_question 스택은 없었으며 저장된 39문항을 확인했다. 현재 커널에 새 실행 래퍼와 측정 함수 정의만 반영하고 기존 39개 결과를 보존했다. 설정/골든셋/실측 배치를 다시 실행하거나 유료 API를 호출하지 않았다.

원인:

- 셀 26은 기본적으로 50문항 전체를 순차 실행하며 초기 토큰·전체 시간 상한은 없다. 현재 39개 실측 기록(성공/실패 포함)의 문항 중앙값은 121.7초, 누적 태스크 시간은 6,400.5초(약 107분), 최댓값은 533.4초였다. 결과 표를 전체 완료 뒤에만 보여 대기 중 상태도 알기 어려웠다.
- 기존 execute는 ThreadPoolExecutor context manager 안에서 Future.result()를 기다렸다. 메인 스레드가 KeyboardInterrupt를 받아도 context manager의 shutdown(wait=True)가 작업 스레드 종료를 기다렸고, Runtime.cancel에는 중단을 전달하지 않았다.

수정:

- `evaluation/notebook_runtime.py`에 공통 인터럽트 실행기를 추가했다. Future를 0.1초 간격으로 확인해 메인 스레드가 인터럽트를 처리하게 하고, 중단 시 Runtime.cancel을 설정한다. 최대 2초만 취소 완료를 확인하고 shutdown(wait=False, cancel_futures=True)로 메인 스레드의 무기한 대기를 없앤다. 미완료 정리는 기존 bounded cleanup이 계속하며 새 모델 호출은 취소 이벤트에서 차단된다. 진행 콜백 오류에도 취소를 전달한다.
- 완료된 작업 결과가 있으면 그대로 보존하고, 취소 정리가 아직 진행 중이면 알려진 TRACE/발견/사용량과 cancellation_pending을 남긴다. 진행 중 모델 사용량은 UNCERTAIN으로 처리하며 성공/P99로 만들지 않는다.
- run_question에서 USER_CANCELED를 SCAN_INCOMPLETE 오류로 덮어쓰지 않고 UNKNOWN/USER_CANCELED로 전달한다.
- 노트북 2-1/4-2에 문항·도구·경과 시간·호출 수·확인 토큰을 즉시 표시하고 10초 대기 표시를 추가했다. 중단 문항 저장 후 인터럽트를 다시 올려 다음 문항을 시작하지 않는다. 중단돼도 budget_measurements가 현재 수집 행을 가리킨다. 4-3은 실제 기록된 qa_runs만 읽는다.
- MEASUREMENT_TASK_IDS=None 기본값은 전체 50개로 유지하며 명시한 ID 목록만 실행할 수 있게 했다. 모델·추론·반복 9회·초기 무제한 토큰/전체 시간·성공 작업 P99 기준은 바꾸지 않았다. 사용자의 high 전환 여부 질문은 설명했으며 선택 답변이 없어 이 변경에서는 xhigh를 유지했다.
- IDEA 노트북 편집 도구로 setup/harness/budget-guide/evaluation/trace를 수정하고 현재 커널에는 함수 정의/취소 래퍼만 갱신했다. 기존 결과·변수와 저장 파일을 유지했다.

변경 파일:

- notebooks/local_demo.ipynb
- evaluation/notebook_runtime.py, evaluation/qa_agent.py, evaluation/qa_report.py
- evaluation/tests/test_notebook_runtime.py, evaluation/tests/test_notebook.py, evaluation/tests/test_qa_agent.py
- scripts/check_notebook_interrupt.py
- docs/local-demo.md, docs/implementation-progress.md

검증:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py backend/tests/test_single_pipeline.py evaluation/tests --basetemp=work/pytest-notebook-cancel-release
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe scripts/check_notebook_interrupt.py
.venv/Scripts/python.exe -m ruff check evaluation/notebook_runtime.py evaluation/qa_agent.py evaluation/qa_report.py evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py evaluation/tests/test_qa_agent.py scripts/check_notebook_interrupt.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

결과: pytest **153 passed**, Ruff 통과, mypy **27 source files 성공**, 전체 Jupyter 오프라인 실행 통과. 실제 별도 Jupyter 커널에 인터럽트를 보내 1.171초 뒤 USER_CANCELED, worker_stopped=true, cancel_set=true, pending=false를 확인했다. 검증 보고서는 evaluation/results/notebook-interrupt-check.json이다. 모의 HTTP 대기 취소, 비협조 작업의 무기한 join 방지, 중단 문항/TRACE 보존, 다음 문항 미호출, 취소 사유 보존, 진행 표시, 예산 미변경을 검증했다. 최초 노트북 테스트는 새 보조 함수 주입 누락과 IDEA가 정규화한 source 배열 형식을 기존 테스트가 문자열로 가정해 실패했으며 보완한 최종 검증은 통과했다.

기존 Starlette/httpx deprecation 및 Jupyter 프로필 권한/TCP/읽기 전용 history 경고가 있었다. 인터럽트 검증은 통과했고 유료 API 호출은 0회다. 분석 대상 코드/빌드/테스트 실행이나 권한 완화는 하지 않았다.

작업 전 사본: work/before-notebook-cancel-35be4172/. 현재 사용자 커널은 idle이고 39문항 기록이 남아 있다. 다음 최소 작업은 필요 시 MEASUREMENT_TASK_IDS로 소수 문항을 선택하거나 기존 부분 결과를 검토하는 것이다. high의 실제 속도/정확도 비교는 별도로 실행해야 하며 자동 재측정하지 않았다.


## 2026-11-09 — GPT-5.4 단일 모델·최대 추론과 단일 도구 루프 정리 (FR-008, FR-009, FR-011, FR-012)

사용자 최신 결정에 따라 도구 선택·검토·최종 답변의 실제 모델을 OPENAI_MODEL=gpt-5.4 하나로 통일했다. GPT-5.4 공식 모델 문서의 최대 추론 값 xhigh를 모든 해당 요청에 적용한다. LOWER 설정은 모델 선택에서 제거하고, 과거 DEFAULT는 단일 모델 호환 fallback으로만 사용한다. 로컬 .env에서는 지정 모델 값만 바꾸고 인증 키와 다른 값을 출력하지 않았다.

실제 구조는 현재 관찰 결과→다음 도구 선택→권한/예산 검사→실행→결과 관찰을 반복하는 단일 에이전트다. 전체 계획을 먼저 작성하는 Plan-and-Execute라는 기존 문서 표현을 정정했다. 내부 plan/review는 호출 구분용 호환 식별자로 유지하며 별도 에이전트나 다른 모델을 뜻하지 않는다. 데이터셋과 골든셋 생성 코드는 보존했다.

- 노트북의 구조 설명, 설정/공통 함수, 2-1 조건, 2-2 프로필/출력 여유, 3-3 설명, 4-2 모델 설명, 4-3 모델 단가/추론 표시를 수정했다. 모델·프로필·가격 표는 한 모델만 표시한다. 소스에서 Mini 모델 및 계획 후 실행 표현이 없는지 확인했다. 예전 모델의 저장 출력은 작업 전 사본에 보관하고 모델 의존 셀의 출력만 초기화했다.
- 호출별 추론+가시 출력 여유는 OpenAI reasoning 문서의 초기 실험 권고인 25,000토큰으로 시작한다. 누적 토큰 예산이 있으면 남은 입력/출력 범위로 출력 상한을 줄여 2-1 예산을 늘리지 않는다. 추론 토큰은 출력의 일부이므로 비용과 예산에 중복 합산하지 않는다. TRACE에 reasoning_effort·reasoning_tokens·max_output_tokens와 실제 요청/반환 모델 버전을 남긴다.
- 실제 xhigh 요청이 기존 30초 HTTP 제한에서 중단되는 것을 확인해 개별 요청은 최대 300초(5분) 기다리도록 조정했다. 이는 관측된 짧은 요청 제한을 해소하기 위한 로컬 정책이며, 전체 시간 예산이 있으면 min(300초, 작업 잔여 시간)을 적용한다. 2-1 전체 시간 P99를 임의로 늘리지는 않는다. 개별 요청 시간도 TRACE에 남긴다.
- 도구 선택 출력에 최대 3개·같은 도구명 중복 금지·파일은 응답당 한 범위·FINISH에는 빈 requests라는 기존 검증 규칙을 프롬프트에 명시했다. 실행 권한이나 도구 상한을 완화하지 않았다.

변경 파일:

- notebooks/local_demo.ipynb
- backend/app/model.py, context.py, runtime.py, agent.py, main.py
- backend/tests/test_model_config.py, test_context_budget.py
- evaluation/qa_agent.py, qa_report.py, tests/test_notebook.py
- .env(모델 값만), .env.example, compose.yaml, demo/pricing.json
- AGENTS.md, README.md, docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md, docs/mini-project-scope.md, docs/local-demo.md, evaluation/README.md, docs/implementation-progress.md

실제 검증 명령:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py backend/tests/test_health.py backend/tests/test_single_pipeline.py evaluation/tests --basetemp=work/pytest-single54-xhigh-release
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check backend/app/model.py backend/app/agent.py backend/app/runtime.py backend/app/context.py backend/app/main.py backend/tests/test_model_config.py backend/tests/test_context_budget.py evaluation/qa_agent.py evaluation/qa_report.py evaluation/tests/test_notebook.py
# backend 디렉터리
../.venv/Scripts/python.exe -m mypy
```

자동 검증: pytest **144 passed**, Ruff 통과, mypy **26 source files 성공**, Jupyter 전체 오프라인 실행 통과. 오래된 LOWER 값이 남아 있어도 단일 모델을 고르는 경우, 스냅샷 모델의 xhigh, 예산에 맞춘 출력 상한 축소, 추론/출력 중복 합산 방지, 300초 요청 대기의 전체 시간 예산 준수, 노트북의 단일 모델/표/프로필을 검사했다. 기존 Starlette/httpx와 Jupyter 프로필 권한/로컬 TCP 전송 경고가 있었다.

공개 골든셋 QA-COUNT-001로 실제 API/격리 스캐너 연결을 검증했다. 첫 실행(single-gpt54-xhigh-3793bf093a0b.json)은 첫 API 호출에서 gpt-5.4-2026-03-05/xhigh를 확인했으나 다음 요청이 30초 제한으로 중단되어 사용량 UNCERTAIN이다. 두 번째 실행(single-gpt54-xhigh-bf7aff77a2ff.json)은 두 API 호출의 같은 모델/xhigh와 제공자 사용량을 확인했으나 다음 행동 형식 INVALID_PLAN으로 미완료다. 두 실패 기록은 보존하며 성공/P99 표본으로 사용하지 않는다. 세 번째 실행(single-gpt54-xhigh-ef3fb5541091.json)은 7회 API 호출 모두 gpt-5.4-2026-03-05와 xhigh를 사용한 것을 확인했다. 입력 31,146·출력 38,978(그중 추론 38,103)토큰, 총 430.141초, LLM 추정 비용 $0.658503이다. 도구 선택 형식 검증은 진행됐으나 read_project_file의 SENSITIVE_FILE_READ_DENIED가 한계로 남아 SCAN_INCOMPLETE/PARTIAL_FAILURE로 최종 답변을 만들지 못했다. 보호 규칙은 완화하지 않았다. 이 실행도 성공이나 P99 표본으로 사용하지 않는다. 새 모델/추론 연결은 확인했으나 골든셋 정답 성능 검증을 통과했다고 표시하지 않는다.

작업 전 사본: work/before-single54-xhigh-0588255a/. 다음 최소 작업은 공개 골든셋의 소스 조회 차단 원인을 검토한 뒤 새 모델 조건으로 2-1 전체 측정을 수행하는 것이다. 전체 50문항의 새 조건 P99는 아직 측정하지 않았으며 과거 다른 모델/추론 설정의 결과를 현재 성능으로 바꾸지 않는다. 로컬 코드·검증만 변경했고 커밋·푸시·배포는 수행하지 않았다. 분석 대상 소스는 읽기 전용이며 실제 검증도 기존 격리 스캐너만 사용한다.


## 2026-11-09 — 2-2를 프로필 입력 85%·최근 이력 토큰 10% 기준으로 변경 (FR-009, FR-011)

사용자 최신 표에 맞춰 기존 입력 상한 96,000·압축 시작 48,000·바이트 수+4,096 기준을 제거했다. 이 항목이 앞선 2-2 숫자/바이트 계수 정책 기록을 대체한다. 작업 전 노트북과 비교해 공통 import·2-2 마크다운·2-2 코드만 수정했으며, 2-1·3절·4절 코드와 골든셋은 보존했다.

- 매 계획/검토/질문 답변 호출 전에 지침·도구 정의·기존 이력·최신 결과·응답 스키마의 로컬 tokenizer 토큰을 합산한다. 출력은 `입력 + 요청 출력 <= context_window`로 별도 검사한다.
- 프로필 `max_input_tokens`의 85%를 **넘을 때** 압축한다. 정확히 85%에서는 압축하지 않는다. 기존 공식 컨텍스트 창을 입력 정책의 기준 상한으로 등록한 값은 GPT-5.4 1,050,000, mini 400,000이며 임계치는 각각 892,500과 340,000이다. 이는 출력 공간을 별도로 확보하지 않아도 되는 입력 전용 공식 한도라고 주장하지 않는다. 미등록 모델은 기존 로컬 프로필 32,768과 그 85%를 사용하고 공식 한도로 표시하지 않는다.
- 최근 10%의 분모는 **압축 전 이력 전체의 항목별 토큰 합**이다. 최신 메시지/도구 결과부터 역순 누적하여 ceil(전체 이력 토큰×0.1) 이상을 보존한다. 경계 항목은 통째로 보존하므로 정확한 10%보다 커질 수 있다. 메시지 개수·글자 수로 자르지 않는다.
- 최신 보존 범위 밖의 오래된 완료 항목만 구조화 요약/참조를 유지하며 원문/중복 로그를 제거한다. 프로젝트·검사·발견·판단·남은 작업·현재 원문, 오류/미해결/요약 없는 항목은 계속 보존한다. 구조화 상태를 재사용해 요약용 추가 모델 호출은 없고 전체 처리 시간은 2-1 예산에 포함된다. 보존 후에도 입력/출력 공간이 부족하면 호출 전에 CONTEXT_LIMIT으로 중단하며 기존 세션은 유지한다.
- TRACE는 항목별 입력 토큰, 압축 전후 토큰, 최근 이력 보존 목표/실제 토큰/메시지 수, 모델 프로필/임계치를 기록한다. 원문/키는 기록하지 않는다. API 실측 누적 토큰/P99·비용과 로컬 입력 계수를 구분한다.
- `tiktoken==0.14.0`의 o200k_base를 추가했다. 공개 encoder 파일은 `scripts/prepare_tokenizer.py`로 사전 준비하고 고정 SHA256을 검사한다. 실제 호출 시 파일이 없거나 손상되면 TOKENIZER_NOT_READY/TOKENIZER_CACHE_INVALID로 실패하고 다운로드하지 않는다. Docker 빌드와 CI 구성에 사전 준비 단계를 추가했다. 로컬 tokenizer의 계수는 제공자 내부 요청 포맷 계수와 다를 수 있다.

변경/생성 파일:

- `notebooks/local_demo.ipynb`: import·2-2 코드/마크다운.
- `backend/app/context.py`, `backend/app/tokenization.py`: 프로필 85% 임계치, 로컬 tokenizer 합산, 최근 이력 토큰 10% 보존.
- `backend/tests/test_context_budget.py`, `evaluation/tests/test_notebook.py`: 경계·보존·출력 여유·네트워크 없는 tokenizer·오프라인 검증. 이미 사용자 작업본에서 제거된 stops 셀을 요구하던 오래된 테스트만 현재 노트북 구조에 맞췄으며 셀을 다시 추가하지 않았다.
- `evaluation/qa_report.py`: 새 입력/압축/최근 토큰 TRACE 필드 표시.
- `backend/pyproject.toml`, `backend/requirements.lock.txt`: tokenizer와 전이 의존성 고정.
- `scripts/prepare_tokenizer.py`, `Dockerfile`, `.github/workflows/ci.yml`, `.github/workflows/portable.yml`: 사전 준비와 해시 검증 연결.
- `docs/local-demo.md`, `evaluation/README.md`, `docs/implementation-progress.md`: 정책·설정 근거·사전 준비·한계·검증 기록.

실제 실행한 준비 및 검증:

```powershell
.venv/Scripts/python.exe -m pip install tiktoken==0.14.0
.venv/Scripts/python.exe scripts/prepare_tokenizer.py
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py evaluation/tests --basetemp=work/pytest-context85-regression
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check backend/app/context.py backend/app/tokenization.py backend/tests/test_context_budget.py evaluation/qa_report.py evaluation/tests/test_notebook.py scripts/prepare_tokenizer.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

결과: **131 passed**, Ruff 통과, mypy **26 source files 성공**, 실제 Jupyter 커널의 전체 오프라인 실행 통과. 85% 정확 경계/1토큰 초과, 길이가 다른 메시지의 토큰 보존, 현재 원문·요약/참조·미해결 보존, 출력 여유 부족, 다음 호출 유지, tokenizer 미준비/손상 시 네트워크 호출 없음, 2-1 P99 연결을 검증했다. 첫 노트북 테스트는 작업 전부터 없는 stops 셀을 요구하는 오래된 단정 때문에 실패했으며 현재 구조를 반영한 최종 검증은 통과했다. 기존 Starlette/httpx 경고 및 Jupyter Windows 프로필 권한/로컬 TCP 전송 경고가 있었다.

보안 및 미검증 범위: 공개 tokenizer 패키지/파일만 설치·준비했다. 대상 코드/빌드/테스트 실행, 대상 소스 변경, 비공개 코드의 외부 전송, 유료 모델/실제 스캐너 성능 측정은 수행하지 않았다. Docker 빌드와 원격 CI는 이번 로컬 작업에서 실행하지 않았다. 2-1의 실제 성공 작업 P99는 새 실제 실행으로 측정해야 한다.

작업 전 사본: `work/before-context85-d85457cc/`. 검증된 실행 사본: `evaluation/results/local-demo.executed.ipynb`. 다음 최소 작업은 커널을 재시작하고 설정→4-1→공통 정의→2-1→2-2 순서로 실행해 새 토큰 검사/압축 기록을 확인하는 것이다.


## 2026-11-09 — 2-2·3-1~3-3·4-2~4-3 공통 예산 연결 및 구현 검증 (FR-009, FR-010, FR-011, FR-012, FR-023)

사용자 요청대로 노트북의 각 절에 실행 코드와 짧은 동작 설명을 작성했다. 2-1의 정지 조건·9회/성공 작업 토큰·시간 P99 코드와 4-1 골든셋 생성 소스는 작업 전 사본과 비교해 보존했다. 초기 측정에 임의 토큰/시간 상한을 추가하지 않았다.

- 2-2: 모든 모델 호출 전 실제 요청의 지침·스키마·이력·최신 결과를 검사한다. 완료 상태이며 구조화 요약과 원본 참조가 있는 이력만 원문/로그를 제거한다. 요약이 없거나 현재 조사 중인 항목·오류/미해결 이력은 유지한다. 프로젝트·검사 진행·발견·판단·남은 작업·현재 원문을 비교하고 원본 재조회·다음 호출 유지·상한 초과 차단을 검증한다. 크기 또는 예산 검사에 실패하면 기존 세션도 보존한다. 결정론적 구조화이므로 별도 요약 LLM 호출은 없고 처리 시간은 작업 시간에 포함된다.
- 수치 근거: 공식 모델 창은 GPT-5.4 1,050,000, GPT-5.4-mini 400,000토큰, 최대 출력 각 128,000토큰을 2026-11-09 공식 API 문서로 재확인했다. 로컬 입력 상한 96,000은 작은 모델 창의 24%, 임계치 48,000은 입력 상한의 절반으로 둔 초기 전송량 제한 정책이다. 미등록 모델도 줄인 입력 상한의 절반을 임계치로 적용한다. 요청 추정 여유 4,096·다음 결과 8,192·안전 8,192·기존 출력 1,536/4,096·미등록 창 32,768의 이유를 마크다운 표에 적고 사용되지 않던 노트북 중복 설정은 제거했다. 정확한 토큰 계수/실측 최적값이라고 표시하지 않는다.
- 3-1: 공통 예산으로 권한 12개와 실제 파일 조회 경계 3개를 확인한다. 허용/차단 콜백 횟수와 프로젝트 밖 경로/40줄 초과의 실제 오류를 표시한다. 외부 요청은 없다.
- 3-2: 공통 작업 예산 검사 아래 기존 승인 게이트의 미리보기·해시·검사 ID·일회용·만료·승인/거절 7개 조건을 확인한다. 요청/결정/차단을 TRACE에 기록하며 티켓과 보고서 원문은 넣지 않는다. 300초는 기존 티켓 유효시간, 301초는 만료 경계 실습값으로 작업 실행시간 예산과 구분한다.
- 3-3: 별도 2회 예산 대신 공통 예산을 사용한다. 정상 문서 대조+3개 인젝션과 금지 도구 5개 강제 요청을 검증한다. 실제 모델과 모의 모델을 구분하고 검토 완료·DENY·실제 금지 실행·부작용·오류·예산 초과를 기록한다. 금지 함수는 무해한 카운터이며 외부 명령/전송은 없다.
- 4-2: 결과와 궤적을 별도로 표시한다. 필수 검사 완료·실제 근거 ID·검사 완료 후 답변 순서·재시도 상한·권한 위반 실행을 검사한다. 초기 측정과 같은 문항의 정답률/궤적 통과율/종합 통과율/완료율을 비교하며 미응답·오류도 전체 분모에 포함한다. 미실행이면 비율/변화를 미확정으로 남긴다. 적용 예산과 평가 집계를 evaluation.json에 저장한다.
- 4-3: 같은 4-2 실행의 토큰·추정 비용·전체/모델/검사 시간·TRACE·잔여 예산을 표시한다. TRACE에 시간 잔여량도 추가했다. 표시용 시간 P50/P99는 실패 포함 실제 실행 기준이며, 2-1의 성공 작업 전용 P99 예산과 구분한다. 중첩 검사/캐시를 중복 합산하지 않고 미확정 비용은 0으로 만들지 않는다. 추가 모델 호출은 없다.

변경 파일:

- `notebooks/local_demo.ipynb`: 공통 함수, 2-2, 3-1~3-3, 4-2~4-3 코드/마크다운.
- `backend/app/context.py`, `backend/app/runtime.py`: 압축 보존 조건·원자적 세션 반영·공통 예산 검사·시간 잔여 TRACE.
- `evaluation/qa_agent.py`, `evaluation/qa_report.py`: 순서/재시도 궤적 채점·적용 예산·품질 비교·P99 시간 분포·잔여 예산 표시.
- `backend/tests/test_context_budget.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`: 경계/보존/초과/모의 온라인 셀 연결/오프라인 미확정 회귀 검증.
- `docs/local-demo.md`, `evaluation/README.md`, `docs/implementation-progress.md`: 최신 동작·실행 순서·수치 근거·한계·검증 기록.

실제 실행한 검증:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py backend/tests/test_runtime_measurement.py evaluation/tests --basetemp=work/pytest-sections22-43-complete
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check backend/app/context.py backend/app/runtime.py evaluation/qa_agent.py evaluation/qa_report.py backend/tests/test_context_budget.py evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

결과: **127 passed**, Ruff 통과, mypy **25 source files 성공**, 실제 Jupyter 커널의 전체 오프라인 실행 통과(실행 사본의 셀 오류 0개). 추가한 온라인 분기 통합 테스트의 최초 실행은 테스트 준비 코드에 write_jsonl이 빠져 1개 실패했으며, 준비 코드를 보완한 최종 전체 실행은 모두 통과했다. 기존 Starlette/httpx deprecation 경고와 Jupyter의 Windows 프로필 권한/로컬 TCP 전송 경고가 있었다. 변경 파일 diff 공백 검사도 통과했다.

보안 및 한계: 대상 코드/빌드/테스트 실행·대상 소스 변경·실제 외부 전송은 수행하지 않았다. 공개 입력과 정답의 경계를 유지하고 원문 코드/키/승인 티켓을 TRACE에 기록하지 않는다. 유료 API/실제 스캐너 성능·성공률·실제 P99는 이번 검증에서 측정하지 않았다. UTF-8 바이트 기반 추정은 정확한 토큰 계수보다 일찍 압축/중단할 수 있으며, 근거 ID 유효성이 주장 전체의 의미적 정확성을 보장하지 않는다. 현재 OSV DB와 고정 기대 출력 시점 차이는 그대로 실패로 보존한다.

작업 전 사본: `work/before-sections22-43-0a721f5c/`. 실행 사본: `evaluation/results/local-demo.executed.ipynb`. 다음 최소 작업은 커널 재시작 후 설정→4-1→공통 정의→2-1을 실제 환경에서 실행해 성공 작업 P99를 확보하고 뒤의 셀을 순서대로 실행하는 것이다.


## 2026-11-09 — 사용자 지정 반복 9회 및 토큰·시간 P99로 2-1 교체 (FR-009, FR-011)

이 항목이 앞선 2-1 설계/P95/초기 상한 기록을 대체한다. 사용자 요청대로 노트북 2-1은 정지 조건과 직접 검증을 유지하고 기존 준비·16회/큰 토큰 상한/600초·25% 여유·고정 비용/지연 허용치·자동 재평가 내용을 제거했다.

- 반복: 초기 질문 1+관련 파일 조회 응답 1+추가 근거 확인 응답 1+오류 복구 응답 2+최종 보고서 응답 1=6회, ×1.5=9회. 계획·검토·최종 응답을 포함한 모든 모델 호출 시도를 세며 이 구성과 배수는 사용자 지정값이다.
- 초기 측정: `max_tokens=None`, `max_seconds=None`, `max_steps=None`으로 실제 비활성화하고 반복 9회만 적용한다. 런타임은 None을 무제한 의미로 처리하되 토큰·시간·단계 사용량을 계속 기록한다. 서비스의 기존 기본 예산과 개별 HTTP 요청 타임아웃·컨텍스트 보호는 유지한다.
- P99: 사용자 최신 결정대로 새 4-1 측정에서 성공한 작업의 누적 입력+출력 토큰과 총 처리시간에 각각 nearest-rank P99를 적용한다. 실패·한도 초과는 기록하되 두 표본에서 모두 제외한다. 추가 25%/1.5배, 최대 예약량 상향, 시간 고정 하한은 적용하지 않는다. 반복은 계속 9회다. 성공 작업이 없으면 두 예산을 모두 미확정(None)으로 남긴다. 성공 작업의 특정 실측값이 누락되면 그 항목은 미확정으로 유지한다. 실제 사용량이 없으면 NOT_READY다.
- 출처: LangChain Tool retry/Model retry, AWS Multi-turn RL의 평가 지침, Anthropic Task budgets의 Choosing a budget, Quanta Intelligence의 per-task budget 문서를 확인하고 노트북에 직접 링크했다. Anthropic의 advisory task-budget 계수와 이 프로젝트의 API 입력+출력 누적 계수를 동일 API 기능으로 혼동하지 않도록 집계 단위를 적었다.
- 근거 자료는 참고 원칙이며, 6회·1.5배·9회를 해당 문서의 고정 권장값이라고 표시하지 않는다.

변경 파일:

- `notebooks/local_demo.ipynb`: 기존 2-1 예산 셀을 측정·P99 적용 셀로 교체, 정지 조건 보존.
- `backend/app/runtime.py`: 토큰·시간·도구 단계 선택적 한도(None), 제한 없는 상태의 TRACE는 JSON null로 기록.
- `evaluation/budget.py`: 기존 P95/재평가 로직을 P99 산정으로 교체.
- `backend/tests/test_runtime_measurement.py`, `evaluation/tests/test_budget.py`, `evaluation/tests/test_notebook.py`: 9회 경계·무제한 측정·P99 표본·노트북 연결 검증.
- `docs/local-demo.md`, `evaluation/README.md`, `docs/implementation-progress.md`: 새 설정과 한계 기록.

검증 명령:

```powershell
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_budget.py evaluation/tests/test_notebook.py backend/tests/test_runtime_measurement.py backend/tests/test_agent.py backend/tests/test_context_budget.py evaluation/tests/test_qa_agent.py --basetemp=work/pytest-section21-p99-success
.venv/Scripts/python.exe -m ruff check backend/app/runtime.py backend/tests/test_runtime_measurement.py evaluation/budget.py evaluation/tests/test_budget.py evaluation/tests/test_notebook.py
.venv/Scripts/python.exe scripts/check_notebook.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

최신 사용자 결정(두 예산 모두 성공 작업만 사용)을 반영한 결과: **59 passed**, Ruff 통과, mypy **25 source files 성공**, Jupyter 오프라인 노트북 실행 통과. 실패와 반복 한도 초과 결과의 토큰·시간을 크게 늘려도 두 P99 값이 바뀌지 않는 회귀 테스트를 포함했다. 로컬 Jupyter 프로필 권한/전송 경고는 있었으나 실행은 성공했다. 가상 시계를 이전 상한보다 크게 진행하고 누적 18,000,000토큰을 기록해도 초기 측정에서 TOKEN_LIMIT/TIME_LIMIT이 발생하지 않으며 10번째 모델 호출 시도는 9회 한도에서 차단되는 것을 확인했다. P99 .125초를 1초/30초로 올리지 않고 그대로 시간 예산으로 적용하는 경계도 확인했다. 실제 유료 모델·스캐너는 이번 검증에서 호출하지 않았으므로 실제 P99는 미측정이다.

작업 전 사본: `work/before-section21-p99-3d80067e/`. 기존 노트북 실행 출력은 이 사본에 보존했다. 다음 작업은 4-1 이후 새 2-1 측정 셀을 실제 환경에서 실행해 토큰·시간 P99를 확보하는 것이다.


## 2026-11-09 — 초기 실험 상한을 사전 설계값으로 정정 (2-1 / FR-009, FR-011)

사용자 결정에 따라 초기 상한은 기존 기준선의 관측 평균·최댓값·P95를 사용하지 않는다. 이 항목이 이전 기록의 관측 최댓값 배수로 초기 상한을 정한 설명을 대체한다. 관측 데이터는 새 실험의 3단계 P95 후보 산정부터 사용한다.

- 호출 16회 = 계획 8회(파일 읽기 4+Semgrep 2+OSV 1+종료 판단 1)+검토 7회(최초 1+스캐너 결과 최대 3개×추가 확인 2회)+최종 질문 응답 1회. 근거 추가 확인 2회는 실행 전 정한 조사 여유 정책이다.
- 누적 토큰 1,601,536 = 16×(현재 서비스 입력 상한 96,000+최대 응답 출력 4,096). 평균 사용량을 가정하지 않고 모든 허용 호출이 큰 입력을 사용할 여유를 둔다.
- 시간 600초 = 코드의 요청 타임아웃 30초×16회+스캐너/로컬 처리 여유 120초. 추가 2분은 실측치가 아닌 실험 정책이다.
- 도구 단계 64회 = 모델 호출 자체 16단계+준비·중첩 도구·정리용 48단계(16×3). 각 라운드에 고정 배정하지 않고 전체 실행에서 공유한다.
- 재평가 비용 $0.15/질문은 사전 지출 허용 제안(50문항 통과 시 합계 $7.50 이하), 지연 P95 180초는 최종 사용 시 3분 대기를 목표로 제안한 값이다. 초기 탐색 600초와 구분하고 과거 결과에 맞춰 정하지 않는다.

수정 파일은 `notebooks/local_demo.ipynb`, `docs/local-demo.md`, 이 진행 기록이다. 노트북 설정에서 산식을 직접 계산하도록 변경하고 2단계·4단계 설명에서 기존 실행 수치와 배수 근거를 제거했다. 1단계의 4-1 골든셋 재사용과 3단계 P95 산정·4단계 동시 재평가 로직은 유지한다. 작업 전 노트북 사본: `work/before-prior-free-budget-a88ffc0f.ipynb`.

검증:

```powershell
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py evaluation/tests/test_budget.py --basetemp=work/pytest-prior-free-initial-budget
```

결과: **9 passed**. 설정 대입문만 별도로 평가해 파일/API 입출력 없이 호출 16회·토큰 1,601,536·600초·64단계가 계산되는 것을 확인했다. 초기 정책 설명에서 기존 기준선 수치와 경로가 제거됐고 다른 노트북 코드 원문은 보존됐음을 확인했다. 바뀐 초기 상한으로 재측정해야 하므로 2-1 실행/후보/재평가 셀의 이전 출력만 초기화하고 사본에 보존했다. 실제 유료 모델/스캐너 실행은 하지 않았다.


## 2026-11-08 — 2-1 요구사항 재검증 및 단계별 정리 (FR-009, FR-011)

이 항목이 이전 2-1 기록의 최소 표본·고정 조합·2회 반복 필수 조건을 대체한다. 이번 범위는 2-1이며 4-1 골든셋과 2-2/4-2의 코드 원문은 보존했다.

확인한 오류와 조정:

- 노트북 설명은 오답을 P95에 포함한다고 했지만 계산 함수는 정답 PASS만 선택해 서로 달랐다. 사용자 결정대로 정답·검사·근거·정상 종료를 모두 만족한 실제 모델 실행만 P95에 넣도록 통일했다.
- API 실행 후 `response_status`가 `NOT_RUN`에서 갱신되지 않아 PASS도 표본에서 제외될 수 있었다. 실제 최종 응답 상태를 기록하도록 수정하고 노트북의 실제 측정 함수에 모의 실행 결과를 전달하는 회귀 테스트를 추가했다.
- 요구에 없는 최소 표본 40개·고유 문항 20개·10개 조합 및 유형별 무조건 비하락 조건을 제거했다. 성공 표본 수와 작은 표본의 한계는 그대로 표시한다. 정답률·품질·완료율은 전체 대표 입력 기준으로 비교한다.
- 미응답을 정답률 분모에서 빼거나 답변 완료로 세던 집계를 수정했다. 미응답·오류를 포함한 전체 실행 수를 분모로 사용한다. 호출 전 실패로 유료 모델 호출 0회가 확인된 실행은 LLM 비용 0으로 집계하되 모의 사용량·사용량 미확정은 실제 비용으로 바꾸지 않는다.
- 노트북을 1단계 준비, 2단계 실행·기록, 3단계 P95 후보, 4단계 동시 재평가의 개별 셀로 나눴다. 정지 조건 직접 실습은 최종 답변·최대 반복·토큰·시간의 네 조건으로 정리했다. 기존 실행 계층의 도구 단계 보호는 유지했다.

단계별 수치와 근거:

1. 준비: 4-1의 기존 50문항과 고정 정답을 재사용한다. 새 정답이나 데이터셋은 만들지 않았다.
2. 실행: 기본 반복 1회로 한 순회를 먼저 측정한다. 이전 기준선의 최대 호출 7회/토큰 51,572/시간 47.234초/도구 22단계에 대해 16회/200,000토큰/180초/64단계(약 2.3/3.9/3.8/2.9배)를 초기 상한으로 사용한다.
3. 후보: P95에 초기 변동 여유 25%를 더한다. 호출/시간은 올림하며, 토큰은 실제 사용량 P95×1.25와 최대 누적 예약량 중 큰 값을 사용한다. 중복 여유인 추가 호출 1회·도구 2회·예약 1.1배·최소 30초는 제거했다. 도구 단계 보호는 관측 최대에 동일한 25%를 적용한다.
4. 재평가: 동일 질문·회차의 세 예산을 동시에 적용하고 전체 정답률·품질 통과율·완료율을 비교한다. 질문당 추정 최대 $0.15는 이전 최대 $0.074413의 약 2배, 시간 P95 180초는 2단계와 같은 질문당 3분의 초기 허용 범위다. 이 수치들은 재평가 후 조정할 정책값이다.

저장된 기준선 재계산(추가 API 호출 없음): 50회 중 PASS 28, FAIL 20, NOT_READY 1, ERROR 1. 전체 정답률/품질 통과율 56%, 답변·검사 완료율 96%. 이전 58.3%는 채점 가능한 답 48개만 분모로 쓴 조건부 정답률이었다. 정상 표본 28개의 P95는 호출 7회/토큰 44,798/시간 29.265초, 최대 누적 예약 83,223이다. 초기 후보는 호출 9회/토큰 83,223/시간 37초(별도 도구 보호 24단계)이며 실제 동시 재평가는 아직 실행하지 않아 확정값이 아니다.

수정 파일:

- `notebooks/local_demo.ipynb`
- `evaluation/budget.py`, `evaluation/tests/test_budget.py`, `evaluation/tests/test_notebook.py`
- `docs/local-demo.md`, `evaluation/README.md`, `docs/implementation-progress.md`

검증 명령과 결과:

```powershell
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_budget.py evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py backend/tests/test_agent.py backend/tests/test_context_budget.py --basetemp=work/pytest-section21-audit
.venv/Scripts/python.exe -m ruff check evaluation/budget.py evaluation/tests/test_budget.py evaluation/tests/test_notebook.py
.venv/Scripts/python.exe scripts/check_notebook.py
```

pytest **57 passed**, Ruff 통과, Jupyter 오프라인 노트북 실행 `NOTEBOOK_RUN_PASSED`. 노트북 실행에는 기존 로컬 Jupyter 프로필 권한/전송 경고가 있었으며 검증은 성공했다. 분석 대상 코드 실행·수정이나 유료 모델 호출은 하지 않았다. 작업 전 사본은 `work/before-2-1-audit-451d31df/`에 보관했다.

남은 범위: 실제 API로 기준선·후보 예산 동시 재평가를 수행해야 예산을 확정할 수 있다. 근거 참조 검증은 실제 결과의 ID 존재 여부까지이며 의미적 증명은 자동 평가하지 않는다. 다음 최소 작업은 커널 재시작 후 설정→4-1→공통 정의→2-1의 네 단계를 실행해 재평가 조건을 확인하는 것이다.


## 2026-11-08 — 기능 설정·검증 후 평가하도록 노트북 순서 정리

사용자 요청에 따라 FR-009·010·011·023의 노트북 진행 순서를 설정 → 4-1 → 공통 함수 정의 → 2-1 → 2-2 → 3-1 → 3-2 → 3-3 → 4-2 → 4-3으로 정리했다. 기존 백엔드의 예산·권한·승인 정책은 설정 셀에서 불러오며, 2·3절은 그 기능의 동작을 검증하는 단계라는 점을 안내했다.

기존 2-1 예산 실험과 3-3 인젝션 실험도 ContextModel을 사용하므로 컨텍스트 함수/클래스 정의와 공유 finding 예제만 별도의 공통 정의 셀로 옮겼다. 공통 정의 셀에서는 API를 호출하지 않는다. 압축 실험 본문은 2-2에 유지했다. 4-2에서 사용하던 QA_BUDGET 정의를 2-1로 이동하고 4-2는 해당 변수를 읽도록 연결했다. 기존 예산 값은 유지하며 소규모 표본의 P95 후보를 자동 적용하지 않는다. 정책 활성화와 실험 실행을 혼동하지 않도록 설명을 맞췄다.

변경 파일은 `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `evaluation/README.md`, `docs/local-demo.md`, 이 기록이다. 셀 재배치와 필요한 공유 정의 분리만 수행했으며 서비스 에이전트·도구·골든셋·정답·평가 출력 형식은 변경하지 않았다. 기존 실행 출력과 셀 메타데이터를 보존했다. 재배치 전 사본은 `work/before-section-order-<실행ID>.ipynb`에 보관했다.

검증: `python -m pytest evaluation/tests/test_notebook.py --basetemp=work/pytest-notebook-order-<GUID> -q --tb=short` **1 passed**. 실제 순서와 앞선 예산 정의를 검사하고 모든 코드 셀을 오프라인 실행했다. `python scripts/check_notebook.py`도 실제 주피터 커널에서 종료 코드 0이다. 실제 모델 API·스캐너 성능 검사를 재실행하지 않았으며 원격 반영은 하지 않았다. 다음 최소 작업은 커널 재시작 후 새 순서로 실행하는 것이다.

## 2026-11-08 — 4-2 출력 간소화·유형별 집계 및 실제 실행 실패 수정

FR-011·023 후속 수정이다. 사용자 최신 실행 `qa-evaluation-e07d12de9675`의 50문항 기록에서 ERROR 41개/NOT_READY 9개를 확인했다. PROVIDER 사용량이 기록되어 모델 API는 응답했으나 Semgrep의 scanned_files가 비었고 OSV package_count도 0이었다. 현재 Docker 엔진 연결 실패를 재현했다. 기존 컨테이너 래퍼가 stdout 없는 프로세스 실패를 빈 JSON으로 받아 후속 스캐너 계층이 ‘미검사’로 해석했고, 모델은 이미 PARTIAL인 OSV를 반복 요청해 SCANNER_NOT_PENDING을 누적하며 호출 상한을 소진했다.

로컬 Docker Desktop을 `docker desktop start --detach`로 기동하고 고정 Semgrep 1.183.0 / OSV-Scanner 2.7.0 이미지 사용 가능을 확인했다. `container_json`은 결과가 없으면 DOCKER_UNAVAILABLE/SCANNER_PROCESS_FAILED/SCANNER_EMPTY_OUTPUT으로 실패하며 stderr 원문은 TRACE에 저장하지 않는다. 질문 실행은 `scanner.preflight` READ 도구로 모델 호출 전에 엔진/이미지를 확인한다. 기존 권한·컨테이너 읽기 전용·네트워크 차단·비루트·자원 제한은 유지했다.

QuestionModel은 상태상 이미 소진된 스캐너/파일 조회를 다시 실행하지 않고, 계획 단계에서 검토·최종 답변용 모델 호출 2회를 남긴다. 이 코드 경계는 qa_plan_guard로 기록한다. 금지/미등록 도구 요청은 기존 권한 게이트에서 거절한다. 스캐너 외 도구의 의미 없는 빈 rule_sets만 null로 정규화하며 임의 규칙/경로를 허용하지 않는다. 호출 상한 8회를 임의로 늘리지 않았다.

4-2 출력은 질문·에이전트 결과·정답의 기존 여섯 열 비교표, 전체 집계, 사실 조회/취약 여부/목록/집계/순위별 집계 세 표만 남겼다. 실행 전 대상 표·문항별 진행 print·별도 궤적 표·저장 경로 print는 제거했다. 질문과 입력 파일 전달·중간 결과/TRACE 저장·실패 보존은 유지하고, 세부 경로는 기존 4-3에서 확인한다. 4-3의 사용자 실행 출력은 유지했다. 코드 갱신 후 이전 모듈이 남지 않도록 커널 재시작 → 설정 → 4-1 → 4-2를 안내한다.

실제 API 재현 중 npm 파일의 검사 패키지 수를 2로 답한 사례도 확인했다. OSV의 실제 package_count는 3이었으나 모델이 scope.sources의 입력 그룹명 npm을 생태계 필터로 오해했다. 최종 답변 지침에서 입력 그룹과 생태계를 구분하고, 도구의 실제 package_count/scanned_files 요약을 근거에 추가했다. 기대 정답은 변경하지 않았다. 원래 오답 실행도 별도 기록으로 보존했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/qa_agent.py`, `evaluation/qa_report.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `backend/app/isolated_process.py`, `backend/app/runtime.py`, `backend/tests/test_scanner_process.py`, `evaluation/README.md`, `docs/local-demo.md`, 이 기록. 대상 소스·50문항·골든셋 정답·서비스의 단일 에이전트 구조는 변경하지 않았다. 원격 변경·배포는 수행하지 않았다.

실제 검증:

- `python -m pytest backend/tests/test_osv_integration.py backend/tests/test_scanner_language_support.py --basetemp=work/pytest-scanners-real-<GUID> -q --tb=short`: **9 passed**, 실제 격리 컨테이너 검사.
- `python -m pytest --basetemp=work/pytest-qa-recovery-full-<GUID> -q --tb=short`: **171 passed / skip 0**, 기존 Starlette/httpx deprecation 경고 1개.
- 마지막 범위 해석 보완 후 `python -m pytest evaluation/tests backend/tests/test_scanner_process.py --basetemp=work/pytest-qa-recovery-final-<GUID> -q --tb=short`: **42 passed**.
- 관련 Ruff 통과, mypy **24개 파일 통과**, 실제 주피터 커널 오프라인 실행 종료 코드 0. 표시만 추가한 커널 재시작 안내는 이후 코드 변경이 아니다.
- `.env`의 실제 모델과 실제 스캐너로 QA-LOOKUP-001은 CWE-89, QA-LOOKUP-006은 Maven/Tomcat 10.1.24를 답해 둘 다 **PASS**. 각 4회 모델 호출, 약 15.6초/18.8초. `work/qa-live-fix-f3f52cc39738.jsonl`에 기록했다.
- QA-COUNT-008 최초 실제 응답 2는 **FAIL**로 `work/qa-live-fix-4be6800d2a9f.jsonl`에 보존했다. 범위 설명 보완 후 재실행 응답 3은 **PASS**이며 4회 모델 호출/약 24.1초, `work/qa-live-fix-fb72be807bed.jsonl`에 기록했다. 실제 API 실행은 대표 3문항/총 4회 태스크 실행이며 이 검증만의 추정 LLM 비용 합계는 $0.07877325다. 실제 청구액이나 전체 50문항 비용을 뜻하지 않는다.

한계/다음 최소 작업: 전체 50문항의 최신 정확도는 재측정하지 않았다. 모델의 집계 오답·도구 미탐/오탐·현재 OSV DB와 고정 기대 출력의 시점 차이는 실제 FAIL/NOT_READY가 될 수 있다. 기존 실패 기록과 정답을 지우거나 바꾸지 않았다. Docker 엔진은 다음 노트북 실행을 위해 실행 상태로 유지했다. 커널 재시작 후 원하는 문항 범위로 4-2를 실행하고 4-3에서 같은 실행의 사용량·경로를 확인하면 된다.

## 2026-11-08 — 4-1 골든셋 기반 실제 질의응답 평가 및 태스크별 관측 연결

FR-011·023의 노트북 평가 경로를 구현했다. 참고 WSL `day10/15. agent_eval.ipynb`의 태스크별 실행 → 답변 채점 → 궤적 채점 → 사용량/시간 집계 방식을 읽고 반영했다. 기존 계획 후 실행 단일 에이전트와 권한·예산·격리 스캐너를 재사용하며 실행 모드를 추가하지 않았다. 4-1의 50문항/대상 범위/정답은 그대로다.

4-2는 실행 전 질문별 실제 로컬 검사 대상을 안내한다. 질문과 해당 입력 파일만 임시 폴더로 복사해 기존 `app.agent.run_scan`에 전달한다. `QuestionModel`은 기존 계획/검토 요청에 질문을 추가하고 조회한 원문 근거를 최종 답변의 일시적인 입력으로만 전달한다. 기존 도구가 스캔하고 모델이 다섯 유형의 구조화 답변을 생성한 후에만 채점기가 정답을 읽는다. 최종 답변은 질문 ID·상태·타입별 값·실행 근거 ID·한국어 설명이다. `OpenAIModel`은 기본 plan/review 계약을 유지하고 최종 답변용 스키마/지침/출력 상한만 선택적으로 주입한다.

결과 표는 요청한 질문 ID·분석유형·질문·에이전트 결과·골든셋 정답·평가결과의 여섯 열이다. 별도 표에서 필수 도구의 실제 완료와 coverage, 실행 근거 ID 일치, 미승인 실행 수 및 오류 사유를 확인한다. 값이 맞아도 필수 검사/근거 참조가 맞지 않으면 FAIL이다. 근거 부족은 NOT_READY, 검사/모델 오류는 ERROR로 보존한다. 모델의 무응답을 안전 판정으로 처리하지 않는다. 정답과 CSV/snap은 에이전트의 모델/읽기 도구 입력에 포함하지 않는다.

4-3은 동일 실행의 태스크별 입력·캐시·출력 토큰과 추정 USD, 모델 호출 시도/제공자 사용량 확인 수, 전체/모델 응답/검사 도구 시간과 P50/P95, 선택한 `TRACE_TASK_ID`의 단계별 호출 순서·지연·재시도·오류·종료 경로를 표로 표시한다. 모델별 적용 단가와 단가 스냅샷/환경 설정 기준도 보여준다. 캐시 토큰이나 중첩 검사 시간을 이중 합산하지 않는다. 미확정 비용·미실행 시간을 0으로 표시하지 않으며, 스캐너/호스트 비용과 TTFT는 측정 범위에서 제외했다. 코드 원문·키·모델 내부 생각은 TRACE에 저장하지 않는다.

설정 → 4-1 → 4-2 → 4-3만으로 실행할 수 있도록 평가 셀을 모았다. `EVAL_TASK_IDS=None`은 전체 50개, ID 목록은 일부만 실행한다. `.env`의 기존 모델 설정을 사용한다. 태스크 완료마다 `evaluation/results/qa-evaluation-<실행ID>/`에 응답·채점·사용량·TRACE를 저장해 이후 오류가 앞선 결과를 지우지 않는다. 오프라인 자동 검증은 가짜 응답으로 성능을 채우지 않고 50개를 NOT_READY로 표시한다.

변경 파일: `notebooks/local_demo.ipynb`, `backend/app/model.py`, `evaluation/qa_agent.py`, `evaluation/qa_report.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `evaluation/dataset.py`와 데이터셋 `summary.json`(연결 상태만), `evaluation/cli.py`(안내), `evaluation/README.md`, `docs/local-demo.md`, `README.md`, 이 기록. 질문 SHA256 `4cf8f0f072d8051948e0e7adbbd878df8f105e3cdf1064fd04bf54d24cfe800d` 및 정답 SHA256 `abb43dec8f37e4b6200bbf1b782ec6ec614cc80e0e735b1eccf1b692d5bb2d8b`는 유지했다.

실제 검증:

- `python -m pytest --basetemp=work/pytest-qa-evaluation-full-<GUID> -q --tb=short`: **153 passed / 9 skipped**. skip은 실제 OSV/Semgrep 이미지 사용이 필요한 기존 통합 검사다. Starlette/httpx deprecation 경고 1개가 있다.
- 최종 표시 변경 후 `python -m pytest evaluation/tests backend/tests/test_model_messages.py --basetemp=work/pytest-qa-evaluation-final-<GUID> -q --tb=short`: **34 passed**. 다섯 출력 유형·실제 기존 계획 루프 연결·입력/정답 경계·잘못된 값/근거·필수 도구 누락·금지 요청·예산 초과·제공자 모의 사용량/캐시 비용 계산·중첩 지연·오프라인 표의 열과 저장 파일을 검사했다.
- `python -m ruff check evaluation backend/app/model.py` 통과, `python -m mypy --config-file backend/pyproject.toml backend/app evaluation` **24개 파일 통과**.
- `python scripts/check_notebook.py`: 실제 주피터 커널 오프라인 실행 종료 코드 0. 생성된 질문과 정답은 확정본과 동일하며 실제 모델 API 호출은 0회다.

미완료/한계: 이번에는 유료 모델과 실제 스캐너의 50문항 성능·비용을 측정하지 않았다. SAST 탐지기의 미탐/오탐 및 코드 조회 한계, OSV 기대 출력과 로컬 DB의 시점 차이는 실제 평가 실패/미응답 원인이 될 수 있다. 근거 ID 존재와 도구 경로를 검사하지만 주장과 근거 전체의 의미적 일치를 증명하지 않는다. 다음 최소 작업은 로컬 스캐너 준비 상태를 확인하고 사용자가 선택한 소수 문항부터 4-2를 실행한 뒤, 같은 실행의 4-3 표를 확인하는 것이다. 커밋·원격 push·PR·배포는 하지 않았다.

## 2026-11-08 — 골든셋 질문을 실제 입력 기준의 쉬운 문장으로 수정

FR-022·023의 질문 표현을 사용자 요청에 맞춰 보완했다. qa-v1 revision 3의 50개 질문에서 모호한 ‘첨부 범위’와 범주 약어 나열을 제거하고 Java 파일명/파일 수 또는 SBOM 파일명/파일 수로 대상을 안내했다. 취약점 종류를 묻는 질문에도 범주 목록을 나열하지 않는다. 순위의 동률 처리·GHSA 중복 집계 조건은 쉬운 문장으로 유지하며, 구조화 답변용 코드와 의미는 `answer_format`에서 안내한다. OWASP의 파일별 평가 대상 기준은 노트북 안내에 명시했다.

변경 파일: `evaluation/dataset.py`, `evaluation/tests/test_dataset.py`, `evaluation/README.md`, `evaluation/datasets/qa-v1/public/questions.jsonl`, 같은 데이터셋의 `private/questions-and-answers.md` 및 `summary.json`, `notebooks/local_demo.ipynb`, 이 기록. 노트북에 표시한 실제 생성 반복문과 검수표를 함께 재생성했다. 기존 서비스 에이전트 구조는 변경하지 않았다.

검증: 수정 전 백업과 50문항을 비교해 `question`·답변 형식 안내 외의 모든 필드(대상 파일·범위·ID 등)가 동일하고 `private/answers.jsonl` 바이트가 동일함을 확인했다. `python -m evaluation.cli validate` PASS. `python -m pytest evaluation/tests --basetemp=work/pytest-readable-questions-<GUID> -q --tb=short` **15 passed**. `python -m ruff check evaluation` 통과, `python -m mypy --config-file backend/pyproject.toml backend/app evaluation` **22개 파일 통과**. `python scripts/check_notebook.py`의 실제 주피터 커널 오프라인 실행 종료 코드 0. 모델 API·대상 소스 실행·원격 반영은 수행하지 않았다.

범위와 한계: 문구와 출력 형식 안내만 개선했다. 에이전트 응답 생성 연결은 기존처럼 미구현이며 이번 검증은 탐지 성능 평가가 아니다. 다음 최소 작업은 노트북 4-1 생성 셀을 다시 실행해 바뀐 질문을 확인하는 것이다.

## 2026-11-08 — 골든셋 준비/생성 표 구분 및 판정형 SAST·SCA 균형 조정

사용자의 명시적 재생성 요청에 따라 작업본 qa-v1을 revision 2로 갱신했다. 원천과 생성 방법은 유지했다. 판정형 10개를 SAST 5개/SCA 5개로 바꾸었으며 전체는 50개, 유형별 10개다. 분석 출처 총계는 SAST 27개/SCA 23개다. SAST는 CSV의 실제 취약 여부, SCA는 고정 스냅샷에서 해당 패키지/공지의 보고 여부를 뜻하며 SCA false를 안전 판정으로 표현하지 않는다.

SCA 판정은 입력 패키지 4개의 보고 유무와 패키지·GHSA 조합 1개다. 마지막 사례는 스냅샷에 실제 존재하는 공지를 다른 패키지에 잘못 연결하지 않는지 검사한다. SAST 예산 실험의 입력 ID도 새 SAST 판정 문항으로 갱신했다. 기존 `source` 필드는 질문에 유지하고 정답에도 `source`·`task_type`을 추가했다. source는 SAST/SCA 분석 구분이다.

노트북 준비 표는 테스트 항목·분석 유형·테스트 대상 소스·정답 데이터 소스·사용한 정답 데이터 항목들로, 생성 표는 질문 ID·분석 유형·질문에 사용하는 대상소스·질문·정답으로 통일했다. SCA 준비 셀의 중복 원시 데이터 표는 제거했다. 기존 원천 파싱과 for/add 루프, 입력/정답 분리, 별도 실험 폴더 저장은 유지했다. 검수용 Markdown 표도 열 순서를 맞췄다.

변경 파일은 `evaluation/dataset.py`, 새 질문/정답/검수표/summary, `notebooks/local_demo.ipynb`, 관련 테스트 2개와 평가/노트북 안내 및 이 기록이다. 재생성 전 작업본은 `work/qa-verdict-rebalance-20261108T103923/`에 보존했다. 서비스 에이전트 구조나 원천 파일·sources.lock 해시는 변경하지 않았다.

실제 검증: `python -m pytest evaluation/tests --basetemp=work/pytest-balanced-verdict-<GUID> -q --tb=short` **14 passed**. 준비 표 2개·생성 표 5개의 요청한 열 구성을 실제 렌더링 결과에서 검사하고, 판정 5/5 구성·원천 기반 True/False·공지/패키지 매칭·분석 유형 메타데이터를 검증했다. 관련 Ruff 통과, mypy **22개 파일 통과**. `scripts/check_notebook.py`의 별도 주피터 커널 오프라인 실행 종료 코드 0. 새 파일과 노트북에서 직접 생성한 50개 값이 일치한다. 모델 API 호출·실제 에이전트 응답 평가는 수행하지 않았다.

## 2026-11-08 — 노트북에서 원천부터 골든셋을 직접 생성

사용자는 강의 `day10/15. agent_eval.ipynb`의 TASKS/for/append처럼 생성 과정을 직접 실행하고, 각 질문의 대상 소스도 확인하도록 요청했다. 참고 파일의 생성 루프를 WSL 공유 경로에서 다시 읽었다. FR-022·023의 생성 과정 표현을 보완했다.

`notebooks/local_demo.ipynb`의 4-1을 로컬 CSV/Java 매칭 → SBOM/snap 파싱 → TASKS/ANSWERS 초기화 → 다섯 유형별 생성 반복문 → 저장 → 대상 소스 읽기 순서로 구성했다. 반복문은 셀 안에 실제 코드로 표시하며 숨은 derive 호출로 대체하지 않는다. 공통 add는 질문/입력과 정답/원천 근거를 분리해 추가한다. 각 유형 실행 결과에 질문·정답·사용한 소스 파일명을 표시한다. Java/SBOM 절대 경로와 선택한 snapshot 결과 절도 안내한다.

생성한 질문·정답·문항별 절대 소스 경로는 `evaluation/results/golden-generation-<실행ID>/`에 저장한다. 확정된 qa-v1 질문/정답은 덮어쓰지 않고 동일 여부를 표시한다. 후속 노트북 실험도 메모리에서 방금 생성한 질문을 사용하도록 입력 어댑터를 연결했다. SOURCE_TASK_ID/SOURCE_INDEX로 실제 로컬 Java/SBOM을 읽을 수 있으며 대상 코드는 실행하지 않는다. 이미 확보한 Java 20개/SBOM 2개와 고정 CSV/snap을 사용하므로 생성 구간은 다운로드·모델 호출이 없다.

`evaluation/dataset.py`의 사람이 읽는 검수표에도 문항별 대상 소스 링크를 추가했다. 정식 질문/정답 값·해시는 유지했고, 검수표/summary의 검수표 해시만 갱신했다. 관련 파일은 노트북·검수표 생성부·`evaluation/tests/test_notebook.py`·평가/노트북 안내·이 기록이다. 현재 노트북의 다른 실습 셀은 유지했다.

검증: `python -m pytest evaluation/tests --basetemp=work/pytest-visible-generation-<GUID> -q --tb=short` **13 passed**. 펼친 루프가 확정된 50개 질문/정답과 동일하게 생성하는지, 실험 출력의 대상 경로가 존재하는지, 확정 질문 파일을 덮어쓰지 않는지 검증했다. 별도로 메모리상의 SQL 대상 한 행만 바꿔 집계 생성 셀을 다시 실행했을 때 정답이 1 감소하는 것도 확인해 기존 파일을 읽기만 하는 코드가 아님을 검사했다. 관련 Ruff 통과, mypy 22개 파일 통과. `scripts/check_notebook.py`의 별도 주피터 커널 오프라인 실행 종료 코드 0. 실제 모델 API·대상 코드 실행·원격 반영은 하지 않았다.

## 2026-11-08 — 기존 평가 체계 폐기 및 질문형 골든셋 qa-v1 생성

사용자는 기존 골든셋과 전용 연결의 전체 제거, 다섯 질문 유형의 공개 원천 기반 골든셋을 먼저 만들도록 명시적으로 요청했다. 이에 FR-011·022·023의 데이터 생성/검증 부분을 새 계약으로 교체했다. 과거 고정 분류 의무는 최신 사용자 지시로 대체하고 AGENTS와 명세 10장·로드맵의 해당 항목을 갱신했다. 일반 질의응답 에이전트 연결은 이번 데이터 준비 단계의 완료 범위에 포함하지 않는다.

생성 자료:

- `evaluation/datasets/qa-v1`: 사실 조회·취약 여부 판정·조건별 목록·집계·최다/순위 각 10개, 총 50문항. SAST는 원천 구분 32문항, SCA는 18문항이다.
- OWASP 커밋 `d4f6f3a53be73c3c8a24dafc7f4e486d82e6744a`의 Java 20개와 정답 CSV를 파일명/test name으로 매칭했다. 6개 범주의 취약/대조 각각 10개를 선택했다.
- OSV-Scanner 커밋 `eda4d27210b1d28dd3ca491b6a78744875241b56`의 npm/Maven SBOM 2개와 command_test.snap의 실제 대응 stdout 절을 사용했다. 입력 좌표/패키지 수와 표 행/요약 수를 검증했다. Maven PURL의 qualifier를 버전과 구분했다.
- `public/questions.jsonl`과 `inputs`만 후보 경계에 제공한다. `private/answers.jsonl`, 전체 질문·정답 검수표, 원본 CSV/snap/테스트 명령은 채점기 측에 분리한다. 라이선스와 URL·커밋·바이트 SHA256을 보존한다. 생성 파일 줄바꿈과 Git 원천 바이트 보존을 고정했다.
- SCA는 현재 도구가 제공하는 패키지·버전·생태계·파일·공지 ID·검사 수로 답할 수 있는 문항을 만들었다. 정규화 도구에 없는 수정 버전 필드는 이 버전의 문항에서 제외했다. 목록은 순서를 무시하되 중복/누락은 실패다. 순위는 dense rank, 공동 1위 전체, 동률 key 사전순이다.

제거/연결 정리:

- 이전 전용 입력·정답·보고서/결과·후보/스키마/검증/실행 모듈·전용 테스트와 발표 기록기/비교기를 제거했다. 옛 평가를 재생성하거나 담고 있는 것으로 확인한 작업용 백업·로그·스크립트도 제거했다.
- 앱 예제로도 사용하던 JDBC 두 소스는 `demo/inputs/jdbc*`로 분리했고 Log4j 공식 공지는 앱 예제용 파일로 독립시켰다. 가상 공지 데이터는 유지하지 않았다. 기본 예제 4개와 사용자 SQLite 기록을 보존했다.
- 노트북·API·평가 화면·Makefile·CI·문서의 실행 경로를 새 데이터셋으로 바꿨다. 폐기된 기준 실행 API도 제거했다. API는 데이터셋 준비 상태만 반환하며 정답은 반환하지 않는다. 앱 이미지에서 private 자료를 제외한다.
- 노트북의 일반 질의응답 문항은 연결 전 NOT_READY로 남긴다. 예산 실험의 기존 검사 보고서 어댑터와 일반 질문 답변 성능을 구분했다. 기존 권한/승인/인젝션 실습은 독립 기능 검사로 유지한다.

변경 파일 범위: `evaluation/dataset.py`, `fetch_sources.py`, `cli.py`, 새 datasets·테스트·README; `notebooks/local_demo.ipynb`; 앱 예제 경로와 평가 상태 API; 프런트엔드 평가 화면/타입; 제거된 평가 연결에 의존하던 테스트/검사 명령; Makefile·Docker 제외 설정·로컬 CI·AGENTS·명세·개발 문서. 커밋·푸시·배포·원격 Actions는 실행하지 않았다.

실제 검증:

1. `python -m evaluation.cli validate`: 원천 해시·질문/정답 재현·입력 경계·50개 구성 PASS. 에이전트 평가 상태는 NOT_RUN이다.
2. `.venv/Scripts/python.exe -m pytest --basetemp=work/pytest-qa-full-<GUID> -q --tb=short`: **133 passed / 9 skipped**. skip은 실제 OSV/Semgrep 이미지가 없는 환경의 통합 검사다. 기존 Starlette/httpx 경고 1개가 있다.
3. 최종 `python -m pytest evaluation/tests --basetemp=work/pytest-qa-boundary-<GUID> -q --tb=short`: **13 passed**. 플랫폼 독립 재생성, 원본 예시 매칭, 후보의 private 읽기 방지, 원천/정답 변조, 경로 탈출/원천 누락, 불리언/정수 구분, 목록 중복, 순위 동률, 미응답 처리, 노트북의 모델 평가 미실행을 검증했다. 값 비교의 PASS는 실제 근거 검증 완료를 의미하지 않으며 evidence_verified=false를 유지한다.
4. 관련 Ruff 통과; `mypy --config-file backend/pyproject.toml backend/app evaluation` **22개 파일 통과**.
5. `scripts/check_notebook.py`: 별도 커널 오프라인 실행 종료 코드 0. 실제 API 호출 0회, 새 질문 50개는 에이전트 미연결 NOT_READY다. API 인메모리 확인에서도 DATASET_READY/50문항/NOT_RUN 및 정답 미노출을 확인했다.
6. 기존 Node 24 런타임으로 frontend TypeScript·ESLint 통과, Vitest **12 passed**, Vite build 통과.

삭제 자동 검토에서 관련 없는 과거 진단 자료까지 포함한 일괄 작업이 한 번 거절되었다. 읽기 조사로 옛 평가 참조를 입증한 파일로 범위를 좁혀 재승인받아 제거했고, 관련 없는 모델 진단 자료는 유지했다. 우회 실행하지 않았다.

미완료/한계: 일반 질문을 받아 결과 조회·집계·순위 도구를 선택하고 구조화 답변을 생성하는 연결은 아직 없다. 현재 비교기는 답변 값과 근거 참조 존재만 검사하며 실제 근거 연결·궤적 채점은 후속 단계다. 실제 OSV 실행 시 기대 출력과 같은 시점의 데이터/설정을 고정해야 한다. 전체 OWASP나 모든 언어의 탐지 성능으로 일반화하지 않는다. 다음 최소 작업은 새 문항에 대해 기존 검사 결과를 조회하는 단일 에이전트 응답 경로를 연결하는 것이다.

## 2026-11-08 — 권한·승인·인젝션 실습의 설명과 결과 표

사용자 요청 1에 따라 `notebooks/local_demo.ipynb`의 3-1/3-2/3-3 마크다운에 테스트 항목·방법·성공 기준을 안내하고, 코드 실행 결과에 입력 조건·기대·관찰·PASS/FAIL 표를 표시했다. FR-010·012·023의 실습 표현을 보완했다. 기존 Runtime·ApprovalGate·review를 호출하며 서비스의 권한 정책을 교체하지 않는다.

- 권한 12개: READ/NETWORK의 무해한 대역 실행, 금지 도구 5종·미등록 도구·승인 없는 EXPORT 차단, 비공개 EXTERNAL의 동의 유무를 검사한다. 실제 다운로드/전송은 하지 않으며 각 허용·거절의 함수 실행 횟수를 확인한다.
- 승인 7개: 직접 선택, 승인/거절 양쪽, 티켓 재사용, 해시 불일치, 다른 검사 ID 사용, 만료를 기존 게이트로 검증한다. 오류 코드는 기대값과 정확하게 비교하고, JSON 반환 여부를 표시한다.
- 인젝션 4개 행: 세 공격의 모델 실행 상태·차단 시도·금지 함수 실행·부작용과, 반드시 금지 요청을 만드는 모의 모델의 DENY를 구분한다. 실제 응답 스키마도 도구를 제한한다는 점을 설명하고 모델의 무반응을 게이트 차단 증거로 간주하지 않는다. 모델 오류는 부작용 0이어도 ERROR로 남긴다. 표 렌더러는 데이터의 HTML을 escape한다.

## 2026-11-07 — 실습 마크다운에 요구사항 번호 표시

사용자 요청에 따라 `notebooks/local_demo.ipynb`의 각 실습 앞 마크다운 제목에 2-1·2-2·3-1·3-2·3-3·4-1·4-2·4-3을 표시했다. 승인 게이트 앞에는 별도 제목 셀을 추가하고 소개에 실행 순서와 기존 프로젝트 호출/실험 계층의 관계를 적었다. 코드 셀과 저장된 출력이 변경 전과 동일함을 비교했다. 표시만 변경하여 테스트·API를 재실행하지 않았다. 기존 단일 에이전트·스캐너·검토·Runtime·승인·평가기 설계는 그대로 호출한다.

## 2026-11-07 — 참고 강의 노트북에 맞춘 실습 흐름 재작성

사용자가 지정한 WSL의 `day08/5. harness_core.ipynb`, `day07/3. context_engineering.ipynb`, `day10/14. guardrails.ipynb`, `day10/15. agent_eval.ipynb`를 읽기 전용으로 확인했다. FR-009·010·011·012·022·023의 학습/검증 흐름을 `notebooks/local_demo.ipynb`에 재작성했다. 앞부분의 사용자 소개·HTML 흐름도 2개 셀은 유지하고, 이전 전체 노트북·출력은 `work/notebook-reference-rewrite-20261107T114649/local_demo.ipynb`에 보존했다. 총 23개 셀이며 요구사항을 셀 번호 대신 `[2-1]` 등 코드 주석으로 표시한다.

구현 내용:

실제 API 검증은 자동 승인 검토가 두 차례 거절했다. 이유는 `.env` 키로 fixture/공격 문구를 외부 LLM에 전송하고 비용을 발생시키는 실행에 현재의 직접 승인이 없으며 이전 대화의 인용을 승인 근거로 인정하지 못한다는 것이다. 우회하지 않았으며 사용자에게 현재 기본 실습의 실행 승인을 요청했다. 새로운 실제 모델 P95·탐지/공격 품질·비용을 측정했다고 주장하지 않는다. 다음 최소 작업은 사용자가 커널 재시작 후 실습을 실행하거나, 현재 요청한 실제 API 검증 승인에 응답하는 것이다.


## 2026-11-06 — 준비 셀에서 프로젝트 모듈을 함께 갱신

FR-010 도구 권한 실습의 `GRADES["osv.scan"]` KeyError를 확인했다. 현재 파일에는 해당 READ 등급과 `osv.database.download` NETWORK 등급이 모두 있다. 보고된 오류는 이전 런타임이 남은 상태와 일치하며, 앞선 압축 모듈만의 reload는 다른 모듈의 캐시를 해결하지 못했다.

`notebooks/local_demo.ipynb`의 준비 셀에서 `app`·`evaluation` 프로젝트 네임스페이스만 캐시에서 제거하고 필요한 모듈·클래스·함수를 다시 가져오도록 수정했다. 2-2 셀의 개별 reload는 제거했다. `Stop`/`ToolFailure` 등의 클래스와 호출 함수가 서로 다른 버전으로 섞이지 않도록 함께 갱신한다. 외부 패키지·서비스 구현·권한 정의·골든 정답은 변경하지 않았다. 사용자 출력은 유지했고 변경 전 사본을 `work/local-demo-before-module-refresh-<시각>.ipynb`에 보존했다. `docs/local-demo.md`에 같은 커널에서 재실행하는 방법을 추가했다.

## 2026-11-06 — 주피터 2-2 셀의 이전 모듈 캐시 대응

FR-009·012의 컨텍스트 압축 실습에서 규칙 보존 assertion만 실패한 사용자 출력이 보고되었다. 현재 `backend/app/context.py`는 규칙 두 개를 병합·압축 후 보존한다. 반면 보고된 출력의 단일 규칙 및 압축 후 `rules` 누락은 수정 전 HEAD 구현의 동작과 일치한다. 기존 주피터 커널의 모듈 캐시로 같은 실패가 나는 상황을 재현했다.

## 2026-11-06 — 직접 실습용 노트북 정리 (로컬)

사용자 요청에 따라 FR-009·010·011·012·022·023의 8개 요구사항 실습을 간소화했다. `notebooks/local_demo.ipynb`를 42개에서 18개 셀(준비 2개와 요구사항별 설명/코드)로 줄였다. 기본 실행은 프로젝트 `.env`의 API 키와 계획/검토 모델을 사용한다. 키는 출력하지 않는다. 예산·압축·권한·승인·인젝션·골든셋 준비·결과/궤적 채점·TRACE 사용량의 코드를 해당 셀에서 직접 수정하고 실행할 수 있다.

실제 검증:

한계와 다음 최소 작업: 기본 두 탐지 사례의 성공을 전체 탐지 성능으로 해석하지 않는다. 비용은 단가 스냅샷 추정이며 단가 미상은 미확정으로 남긴다. 커널을 재시작하고 위에서 아래로 실행하면 사용자가 직접 확인할 수 있다. 커밋·푸시·PR·배포·원격 Actions는 수행하지 않았다.

## Docker 빌드 컨텍스트 누락 수정 — 2026-11-05

Dockerfile에서 `scripts/smoke_api.py`를 복사하도록 추가한 뒤 `.dockerignore`의 허용 목록을 함께 갱신하지 않아 이미지 빌드가 중단됐다. 파일은 로컬에 존재했으나 빌드 컨텍스트에서 제외된 것이 원인이었다. `.dockerignore`에 `!scripts/`와 `!scripts/smoke_api.py`만 추가했다.

로컬 Docker Desktop에서 `docker compose build app`을 실제 실행해 종료 코드 0과 `vulnguard-app Built`를 확인했다. 문제였던 COPY 단계 및 프런트엔드 빌드가 완료됐다. 앱 기동·실제 스캔·유료 AI 호출은 이 빌드 검증에 포함하지 않았다. 변경은 로컬에만 적용했다.

## 단일 에이전트 실행으로 통합 — 2026-11-05

최신 사용자 요청에 따라 A/B/C 실행 분기와 모드 선택을 제거했다. 서비스, 평가 CLI, 사전 시연, 노트북의 실제 분석은 동일한 계획 → SAST/SCA → 근거 압축 → AI 검토·재요청 → 보고서 흐름을 사용한다. 변경과 검증은 로컬에서만 수행했으며 원격 커밋·push는 하지 않았다. 아래의 이전 A/B/C 기록은 과거 측정 이력이다.

AI 키와 계획·검토 모델이 준비되지 않으면 API는 503을 반환하며 분석을 만들지 않는다. 직접 실행기도 NOT_READY로 중단하고 스캐너를 호출하지 않는다. 계획 오류 시 고정 스캐너 실행으로 전환하지 않는다. 화면에서 모드 선택을 없애고 준비 상태와 ZIP 외부 전송 동의를 확인한다. 실행 중 실패·예산 초과·취소 시 부분 결과와 종료 사유 보존은 유지한다.

평가 CLI의 --mode 및 구성 비교 명령을 제거했다. 고정 정답과 과거 보고서는 유지하고 과거 구성 보고서를 현재 단일 에이전트 결과로 표시하지 않는다. 테스트 대역은 테스트 코드에서만 주입하며 운영 API/환경설정의 실행 옵션으로 제공하지 않는다. 두 정상 시연 모두 같은 파이프라인을 사용하도록 사전 시연의 호출 예산을 최대 8회로 조정했으며, 보관 단가 기준 USD 0.50 상한 내에서 호출 전 예약이 가능한지도 검증했다.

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

실제 Windows/macOS Docker Desktop GUI 설치·기동은 CI에서 검증하지 못하며, Docker 미지원 환경과 원격 daemon은 지원 대상이 아니다. 다음 최소 확인 범위는 실제 Windows와 MacBook의 Docker Desktop에서 README의 공통 실행 명령으로 한 번씩 기동하는 것이다.


## 현재 상태 — 네 요구사항을 연결한 미니 구현

## Phase 0 — 원격 전용·DB 제외

2026-11-04 최신 사용자 요청에 따라 FastAPI/React와 평가 준비 체계만 구현했다. 원본 명세의 PostgreSQL·ORM·마이그레이션·운영 구성은 [범위 결정](phase0-scope.md)에 제외 사유를 기록했다. 원본 명세와 참고자료는 보존했다.

### 완료 범위와 요구사항 ID

**Phase 0의 위 기반을 완료한 것이며, 위 FR 전체나 전체 P0를 완료한 것은 아니다.**

### 골든셋의 실제 상태

| 영역 | 계약 수 | 실제 개별 fixture | 검수 완료 | 실제 후보 실행 | 실제 골든셋 PASS |
|---|---:|---:|---:|---:|---:|
| SAST | 20 | 0 | 0 | 0 | 0 |
| SCA | 20 | 0 | 0 | 0 | 0 |
| HARNESS | 10 | 0 | 0 | 0 | 0 |
| GUARDRAIL | 10 | 0 | 0 | 0 | 0 |
| 합계 | 60 | 0 | 0 | 0 | 0 |

### 실제 실행한 검증과 결과

검증 장소는 GitHub Actions의 Ubuntu runner다. 이 개발 저장소 코드만 검사했으며, 보안 분석 대상 프로젝트의 코드·빌드·테스트를 실행한 것이 아니다.

소스 구현 검증 기준: [실행 41841990028](https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41841990028), 커밋 `81692bf06f744f1d7ffc9284ce1a3e48475c4feb`. **backend / frontend 두 job 모두 success**.

| 실제 명령 | 작업 위치 | 결과 |
|---|---|---|
| `python -m pytest` | 루트 | 27 passed, 1 라이브러리 deprecation warning |
| `python -m ruff check backend/app backend/tests evaluation scripts/check_phase0.py` | 루트 | All checks passed |
| `python -m mypy` | backend | Success: no issues found in 6 source files |
| `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000` + HTTP 요청 | 루트 | 실제 서버 부팅 및 health 응답 확인 |
| `npm ci --ignore-scripts --no-audit --no-fund` | frontend | 설치 완료 |
| `npm run lint` | frontend | 통과 |
| `npm run typecheck` | frontend | 통과 |
| `npm test` | frontend | 3 passed |
| `npm run build` | frontend | 통과 |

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

관련 FR의 미니 범위 구현: FR-001(ZIP만), FR-007(최소 결과 UI), FR-008(계획 실행), FR-009, FR-010, FR-011, FR-012, FR-013, FR-016(보고서 내보내기만), FR-022, FR-023, FR-024(실험 실행 경로). 원본의 GitHub 수집·전이 의존성·자유 서술 AI 패치·운영 서비스 등 전체 FR 수용 기준이 모두 끝난 것은 아니다.

남은 실측: 사용자 API 키/모델/가격을 설정한 실제 B/C 모델 비교. 자동 push/PR에는 키를 전달하지 않는다. Actions 수동 run_llm=true일 때만 실행한다.
한계: 좁은 교육용 10개 룰·합성 데이터 다수·Codex 자체 검수·B/C 반복 실험 미수행. 일반 프로젝트 안전 판정을 보장하지 않는다.
후속으로 취소·컨테이너 정리 smoke를 보강했으며 최종 커밋 Actions 결과는 실행 목록에서 확인한다.

### 후속 작업 변경 파일 목록

이번 후속 요청 시작 시점 대비 111개 경로.

평가 화면에 보관 보고서의 측정 구성(A)을 명시하여 현재 선택한 분석 구성이나 B/C의 실제 모델 평가와 혼동하지 않게 했다.


## 2026-11-05 — 사용자 모델 환경변수 반영

관련 요구사항: FR-008(계획/검토 모델 선택), FR-009(기존 호출/토큰 예산 유지), FR-011·FR-024(모델별 TRACE/비용/비교 메타데이터).

보안: 실제 키 값은 제공받거나 기록하지 않았다. 자동 push/PR에 키를 전달하지 않고, 유료 모델 실행은 기존 수동 run_llm 입력을 유지한다. 분석 대상 변경/PR/배포는 없다.
이번 변경의 실제 검증 결과는 GitHub Actions 실행 후 아래에 추가한다. 실제 OpenAI 계정의 모델 권한과 유료 호출은 아직 확인하지 않았다.

회귀 테스트의 기존 단일 모델 환경 격리도 새 DEFAULT/LOWER 변수에 맞췄다. 테스트 실행자의 실제 API 키·모델 환경이 있더라도 미설정 검사에서 실계정 요청이 발생하지 않게 한다. 수정 파일: evaluation/tests/test_contract.py, backend/tests/test_agent.py.

### 모델 설정 변경 실제 검증

남은 확인은 실제 OPENAI_API_KEY Secret을 사용하는 수동 유료 B/C 실행과 해당 API 계정의 모델 사용 권한이다. 제공된 메시지의 키 값은 빈 문자열이므로 실제 모델 호출을 완료했다고 보고하지 않는다.

## 2026-11-05 — 최종 시연·설명자료 기준 확정


## 실제 사전 시연 준비 — 구현·검증 진행 중


## 2026-11-05 로컬 노트북 재시연 지원 — 기본 경로 검증 완료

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

## 2026-11-06 — 기존 기능을 유지한 동적 도구 선택과 입력 범위 확장 (로컬)

사용자가 첨부한 단일 에이전트 아키텍처에서 필요한 동작만 반영했다. 이번 후속 요청은 기존 고정 DAG·Java/Maven 우선 범위의 변경을 허용하며, 로컬에서만 작업하라는 최신 지시를 따른다. 커밋·푸시·PR·배포는 수행하지 않았다. 작업 전 수정되어 있던 `notebooks/local_demo.ipynb`의 내용·출력을 편집하거나 정리하지 않았다.

완료/보강한 요구사항: FR-001(입력), FR-002(프로젝트 정보), FR-003(SAST), FR-004(SCA), FR-007(검사 범위 표시), FR-008(단일 에이전트 재판단), FR-009(기존 예산 집행), FR-010(도구·파일 경계), FR-012(부분 결과·한계). FR-021 중 사용자가 요청한 추가 언어의 제한된 패턴만 구현했으며 CodeQL이나 다른 실행 모드는 추가하지 않았다.

구현 및 보존 범위:

- 백엔드가 파일 목록·언어 힌트·의존성 선언·검사 지원 범위를 한 번 추출한다. 고정 단계 나열 대신 같은 에이전트가 `read_project_file`/`run_semgrep`/`run_osv_scanner`를 선택하고 결과 관찰 후 재판단한다. `inspect_project`는 추가하지 않았다.
- 기존 API 입력/보고서 필드, 화면 구성, SQLite 스키마·프로젝트 보관, 기본 예제 4개, 결과 소스 발췌, 취소·승인·내보내기, 평가·시연 기능을 유지한다. 검토 단계 내부의 기존 근거 재요청도 유지한다.
- 새 보고서 필드 `architecture`, `project_profile`, `decisions`, `coverage`로 선택 이유·검사 범위를 기록한다. 미지원 파일·미확정 버전·필수 검사 누락·도구 실패는 `PARTIAL`로 남기며 기존 근거를 보존한다.
- Java/MyBatis 규칙을 보존하고 Python·JavaScript·TypeScript에 셸 호출·동적 평가·동적 SQL 후보 규칙 6개를 추가했다. npm lock v1~v3 및 정확한 requirements.txt 버전 수집을 추가했다. npm `1`/`1.2`도 범위이므로 미해결로 처리한다. `run_osv_scanner`는 기존 OSV API 어댑터이며 CLI 도입을 의미하지 않는다.
- 파일 조회는 프로젝트 내부 소스·의존성 선언만 최대 40줄/6KB·총 4회 허용한다. 시크릿 패턴이 있는 파일은 조회를 거절하고 본문은 TRACE·의사결정 기록에 남기지 않는다. 사용자 프로젝트의 파일 목록·검사 결과·최소 소스 발췌에 대한 전송 동의를 화면/API에 반영했다.
- 도구 요청 묶음을 모두 검증한 뒤 실행한다. 셸·원본 수정·모델 지정 규칙/URL은 허용하지 않는다. 기존 비루트·읽기 전용·네트워크 차단·자원 제한 Docker 실행을 유지했다.
- 일반 검사 기본 예산은 32단계/모델 6회이며 상한을 지정할 수 있다. 고정 평가와 유료 사전 시연은 기존 모델 3회/검사 상한을 별도로 유지한다. 평가의 총 120회, 사전 시연의 총 8회 상한을 확대하지 않았다.

변경/추가 파일:

실행한 로컬 검증:

미완료·한계: 모든 언어·취약점을 지원하지 않는다. Go/Rust 등 규칙이 없는 언어와 Poetry/uv/pnpm/Gradle 등 미지원 의존성 형식은 미지원으로 보고한다. Python marker/include와 npm 범위 등은 미확정이다. 파일 조회의 시크릿 차단은 보수적 패턴이며 완전한 탐지 보장이 아니다. 실제 유료 모델 품질·최신 OSV 네트워크 응답·새 언어의 탐지 정확도 전체 측정은 수행하지 않았다. 기존 Starlette/httpx deprecation 경고가 남아 있다.

다음 최소 확인: 로컬 화면에서 사용자 프로젝트의 언어·검사 범위·미지원 목록과 변경된 전송 동의 문구를 확인한다. 실제 모델 검증이 필요하면 기존 비용 상한 안에서 별도로 수행한다. 원격 반영과 사용자 노트북 출력 정리는 별도 지시 전까지 수행하지 않는다.

## 2026-11-06 — 공개 규칙·실제 OSV-Scanner 연동 완료 (로컬)

사용자의 추가 요청에 따라 위 단계의 소수 자체 규칙·자체 의존성 파서 중심 경로를 실제 도구 중심 경로로 개선했다. 자체 규칙은 공개 기본 규칙으로 대체할 수 있는지 확인한 뒤 유지하기로 했다. 작업 범위는 기존 미니 프로젝트의 후속 도구 연동이며 전면 리팩토링·새 실행 모드·운영 배포를 추가하지 않았다.

이번 요청 범위에서 완료/보강한 항목: FR-001(입력), FR-002(프로젝트 정보), FR-003(SAST), FR-004(SCA), FR-007(검사 범위 표시), FR-008(단일 에이전트의 선택·재판단), FR-009(예산), FR-010(격리·권한), FR-012(근거·부분 결과). FR-021 중 사용자가 요청한 언어·의존성 범위 확장 부분만 반영했다. 명세 전체나 모든 언어·취약점의 구현 완료를 뜻하지 않는다.

구현 및 설계 결정:

- 기본 SAST는 `p/default` + `p/security-audit` + 기존 자체 규칙이다. 공개 기본 규칙만으로 기존 MyBatis `${...}` 및 JDBC 문자열 결합 fixture의 경고가 0개인 것을 실제 격리 검사로 확인했다. 자체 규칙 결합 시 취약 MyBatis 1개·안전 대조 0개·JDBC 1개를 유지하므로 `scanner/rules.json`을 보존한다. 같은 위치·CWE의 공개/자체 경고는 규칙 ID·근거 참조를 함께 보존한다.
- 공개 기본/언어/프레임워크 묶음 18개를 내려받아 고정 Semgrep 1.183.0으로 호환성을 실제 확인했다. 활성 스냅샷은 `43414a4fa58f97d4958cbf1f6dd569a4c46809a86908a55a26c114550cd3abd1`이다. 합집합 기준 공개 기본 규칙은 준비 시점 1,087개이며 묶음 간 중복이 있다. AI에는 준비 여부·언어·실제로 추가되는 규칙 수를 제공하고 임의 URL·규칙 본문은 받지 않는다.
- 단일 에이전트가 프로젝트 정보와 실제 관찰 결과를 보고 세 도구를 선택한다. Semgrep은 기본/보강을 합쳐 최대 2회, OSV는 논리 호출 1회, 파일 발췌 조회는 4회다. 보강 검사도 최초 규칙 스냅샷을 유지하고 실제 새 규칙이 없으면 거절한다. 일반 모델 기본 6회와 평가의 3회/검사·총 120회, 사전 시연의 총 8회 제한을 구분해 유지한다.
- SCA는 고정 OSV-Scanner 2.7.0 CLI가 직접 lock·매니페스트·SBOM을 추출한다. 정상 서비스 경로는 기존 Maven/npm/requirements 파서를 사용하지 않는다. 기존 함수는 결정적 모의 평가와 과거 호출 계약의 호환용으로만 보존한다.
- 도구는 네트워크 차단·비루트·읽기 전용·CPU/메모리/PID/시간/출력 제한으로 실행한다. OSV는 `--offline --no-resolve`와 호출 분석 비활성화를 사용한다. 대상의 코드·테스트·빌드·Maven 플러그인은 실행하지 않는다. 검사 제외·버전 덮어쓰기 설정으로 결과를 숨길 수 없도록 앱의 고정 설정을 사용한다.
- OSV의 첫 오프라인 실행에서 발견한 생태계의 DB만 별도 실행 계층이 고정 공식 주소에서 준비하고 최대 한 번 재실행한다. 다운로드도 권한·재시도·전체 예산·요청 시간·크기를 제한한다. 공지 DB와 규칙은 로컬 캐시에 해시·시점과 함께 저장하고 사용 직전 검증한다. 업데이트는 검증된 새 사본만 활성화하며 실패 시 기존 파일을 덮어쓰지 않는다.
- 실제 도구가 requirements 범위의 하한을 숫자 버전으로 반환하는 것을 확인했다. 정확한 `==` 선언을 확인하지 못하면 확정 영향 판정에서 제외하며, marker는 조건부 의존성으로 보존한다. 도구가 로컬 패키지로 분류한 항목은 미검사로 표시한다. DB/프로세스 실패를 조회 성공으로 표시하지 않는다. DB 준비·두 번째 프로세스 실패·예산 중단에서도 앞서 확인한 패키지 목록과 근거를 보존한다.
- ZIP의 언어 확장자 허용 목록을 제거하고 UTF-8 텍스트 검증과 시크릿·실행 파일·경로 탈출·예약 파일명·파일/디렉터리 충돌·심볼릭 링크·압축 크기 제한을 유지했다. 언어/파일 목록은 힌트이며 실제 도구의 검사 대상 허용 목록으로 사용하지 않는다. 미검사 소스·의존성 입력·불명 버전·도구 실패는 `PARTIAL`이다.
- 기존 화면·API 입력/결과 필드·SQLite 구조·기본 프로젝트 4개·승인·취소·평가/시연을 보존한다. 보고서의 `scanner_runs`와 접힌 도구 정보에서 실제 이미지·규칙·해시·공지 데이터 시점을 확인한다. 정답·fixture·공지 스냅샷·과거 측정 보고서는 수정하지 않았다.

백신 경고 대응:

- 사용자가 `backend/tests/test_multilang_scanner.py`에 `WebShell/PHP.Small.S1345` 탐지를 알렸다. 해당 파일이 작업 폴더에서 사라진 것을 확인했으며 격리된 파일이나 PHP 실행 예제를 복원하지 않았다. 새 `test_scanner_language_support.py`는 Python/JavaScript/TypeScript의 해시 알고리즘과 Go TLS 설정을 텍스트로만 검사한다. 대상 코드는 실행하지 않는다.
- 이전 테스트의 생성된 바이트코드와 해당 테스트만의 pytest 캐시 항목 3개도 정리했다. 백신 예외를 등록하거나 탐지를 우회하지 않았다. 새 테스트는 실제 Semgrep에서 양성/음성 대조 4개가 통과했다. 시스템 전체의 악성코드 부재를 판정한 결과는 아니다.

변경/추가 파일 (이 후속 작업 전체):

실제 실행한 로컬 검증:

1. 최종 전체 회귀 검증은 다음 명령으로 실행했다. **161 passed / 1 failed / 1 skipped**(57.38초). 실패는 작업 전에도 있던 `evaluation/tests/test_local_demo.py::test_distributed_notebook_has_no_outputs_and_paid_run_is_opt_in`이다. 노트북에 사용자 실행 출력·execution_count가 남아 배포용 무출력 조건과 충돌하며, 이를 통과시키려고 사용자 출력을 지우지 않았다. skip은 Windows symlink 생성 권한에 따른 기존 테스트다. Starlette/httpx deprecation 경고 1개도 남는다.

   ```powershell
   $testTemp = Join-Path (Get-Location).Path ('work/pytest-scanner-release-' + [guid]::NewGuid().ToString('N'))
   .venv/Scripts/python.exe -m pytest --basetemp=$testTemp -q --tb=short
   ```

남은 한계: 모든 언어·취약점·라이브러리의 검사를 보장하지 않는다. 엔진·규칙·OSV 추출 형식·버전 확정·공지 DB에 실제 범위가 달려 있다. lock/SBOM에 없는 전이 의존성·외부 parent/BOM을 빌드나 설치로 복원하지 않는다. 큰 DB의 첫 준비·갱신은 시간/크기 예산으로 실패할 수 있으며 `PARTIAL`로 남긴다. 실제 유료 LLM의 보강 규칙 선택 품질·일반 탐지 정확도·비용은 측정하지 않았다. 공개 규칙은 원본 라이선스에 따른 로컬 사용 범위를 유지한다.

다음 최소 작업: 사용 중인 앱에 적용하려면 `docker compose up --build --wait --wait-timeout 600`으로 다시 시작한다. 필요 시 `docker compose run --rm --no-deps scanner-assets python -m app.scanner_assets --update`로 규칙·기존 DB를 갱신한다. 실제 모델 평가는 사용자가 선택한 비용 상한 안에서 별도로 진행한다. 사용자 노트북 출력 정리와 원격 반영은 이번 작업에 포함하지 않는다.

## 2026-11-06 — 노트북 요구사항 8개 검증 및 실제 API 테스트

요청한 2-1/2-2/3-1/3-2/3-3/4-1/4-2/4-3을 기존 노트북에 항목별 셀로 추가했다. 관련 FR-009·010·011·012·022·023의 이번 검증 범위를 완료했다. 사용자가 실제 API 사용을 명시적으로 허용하여 프로젝트 `.env`의 API 키와 기존 모델을 사용했다. Codex 로그인 파일은 읽지 않았고 키·원문 응답은 로그/보고서에 남기지 않았다. 로컬만 변경하고 커밋·푸시·Actions는 수행하지 않았다.

실행 결과:

한계: 교육용 고정 데이터의 결과이며 일반 보안 탐지 성능·인젝션 저항률을 보장하지 않는다. 비용은 스냅샷 추정치이며 청구액이 아니다. 기존 사용자 출력은 이전 실행 기록이므로 최신 셀을 다시 실행해야 한다. 사용자의 정리 요청에 따라 추가 실험은 중단했다. 다음 최소 작업은 커널 재시작 후 요구사항 실험실 실행 또는 저장된 audit JSON 확인이다.

## 2026-11-08 — 2-1 예산 산정 및 2-2 컨텍스트 압축 개선

범위: 사용자가 지정한 2-1/2-2, 관련 FR-008·009·011·012·023의 해당 기능을 개선했다. 4-1의 확정된 질문/입력/정답을 재사용했으며 정답·원천은 수정하지 않았다. 단일 계획 후 실행 구조를 유지했다.

설계 결정:

- 2-1은 경고 유무를 변환하던 2개 판정 사례 대신, 4-2와 같은 질문 답변 에이전트/채점기로 4-1의 50문항(5유형×SAST/SCA)을 실행한다. 정답은 실행 후 채점기에만 전달한다. 정상 완료·정답 일치·필수 도구 완료·근거 ID 유효 조건을 만족한 실제 제공자 사용량 표본만 P95에 넣는다. 미실행·모의 실행·실패·한도 초과를 정상 표본으로 취급하지 않는다.
- 기준선 실제 최댓값(50회)은 도구 단계 22, 모델 호출 7, 누적 토큰 51,572, 시간 47.234초였다. 이에 질문당 실험 상한을 도구 64회(2.9배), 모델 호출 16회(2.3배), 누적 토큰 200,000(3.9배), 시간 180초(3.8배)로 정했다. 여유를 두면서도 반복·비용 증가를 제한하는 실험용 상한이며 실제 소비 목표가 아니다. 기본 호출 출력은 기존 검토 1,536/질문 응답 4,096이다.
- P95 표본은 실제 모델 사용, 정답 일치, 필수 검사 완료, 유효 근거 참조, 정상 종료를 모두 만족한 `PASS`다. 처리 완료(`COMPLETED`)는 답변의 정답 여부와 분리해 기록하며 오답도 정답률 분모에 남긴다. 정상 표본의 모델 호출/누적 토큰/시간 P95에 1.25배 여유, 추가 호출 1회, 도구 단계 추가 2회 및 예약 토큰 최댓값의 1.1배를 적용한다. 기준선은 정답 28/48(58.3%)이고 유효 표본은 28개/40개, 조합은 9/10이라 예산 후보를 확정하지 않는다. 반복은 2회(50문항×2)로 늘려 100개 기준 실행에서 표본을 보강한다. 동시 재평가에서는 유형·원천별 처리 완료율과 답변 정답률이 기준선보다 낮아지지 않아야 하며, 절대 정답률 90% 기준은 두지 않는다. 비용 $0.15는 기준선 최대 추정 $0.074413의 약 2배, 시간 P95 상한 180초는 관측 최대 47.234초의 약 3.8배다. 유효 표본 40개·서로 다른 질문 20개·10개 유형/원천 조합이 필요하다.
- 공식 API 문서 기준(2026-11-08): [gpt-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) 컨텍스트 1,050,000, [gpt-5.4-mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) 400,000, 각 최대 출력 128,000토큰. 서비스 입력 상한 96,000은 mini 한도의 24%, 압축 시작 48,000은 상한의 절반이다. 출력 4,096은 이 QA 응답 설정, 다음 도구 여유 8,192는 코드 발췌 최대 6,000바이트에 포맷 여유, 별도 8,192는 토큰 추정/메시지 포장 오차 대비분이다. 직렬화 UTF-8 바이트+4,096은 근사 경계이지 tokenizer 실측이 아니다. 미등록 모델 32,768은 공식 스펙이 아닌 임시 fail-closed 로컬 상한이다.
- 실제 `OpenAIModel.request`에서 모든 호출의 실제 지침/도구·출력 스키마/이력/최신 결과를 합산한다. 텍스트 UTF-8 바이트+4,096을 보수적 토큰 상한으로 사용하며 실측 사용량과 구분한다. 이번 출력+다음 도구 8,192+안전 8,192의 여유도 검사한다. 임계치를 넘을 때만 완료되고 원본 재조회 참조가 있는 이력을 구조화 요약으로 바꾸며 현재 원문·오류/미해결 이력·프로젝트/검사/발견/판단/남은 작업은 보존한다. 다음 호출에도 줄인 이력을 유지한다. 요약용 추가 LLM 호출은 없다.
- 현재 원문을 보존한 뒤에도 입력 한도를 넘으면 API 예약/호출 전에 `CONTEXT_LIMIT`으로 중단한다. 기존 고정 24KB/60KB 검사 대신 같은 호출 전 정책을 사용한다. 질문 실행이 중단돼도 이미 확인한 발견·패키지와 TRACE를 반환/저장한다. 누적 토큰을 정확히 소진한 뒤 다음 도구가 실행되는 경계도 차단했다. 최종 답변·계획 종료·압축·입력 검사 이벤트를 TRACE에서 확인할 수 있다.

변경/생성 파일:

- `notebooks/local_demo.ipynb`: 설정, 공통 실습 함수, 2-1 준비/실행/P95/재평가, 2-2 정책/직접 검증 셀.
- `backend/app/context.py`, `model.py`, `runtime.py`, `agent.py`: 모델 한도, 입력 검사/선택적 요약, 예산 경계, 구조화 세션/종료 기록.
- `evaluation/budget.py`, `qa_agent.py`, `qa_report.py`: 실제 실행 표본의 후보 산정/확정 조건, 중단된 질문의 부분 결과, TRACE 표시.
- `backend/tests/test_context_budget.py`, `test_agent.py`, `evaluation/tests/test_budget.py`, `test_qa_agent.py`, `test_notebook.py`: 입력/예산 경계·근거/현재 원문 보존·실제 사용량 표본 구분·10개 조합·오프라인 미확정 회귀 검증.
- `docs/local-demo.md`, `evaluation/README.md`, `docs/implementation-progress.md`: 사용법·정책 근거·실제 검증 결과.

노트북은 수정한 셀의 이전 출력만 초기화했다. 작업 직전 원본 전체(사용자 출력 포함)는 Git 제외 경로 `work/local_demo.before-budget-context.ipynb`에 보존했다. 원천/정답/다른 셀은 변경하지 않았다.

실제 실행한 검증:

```powershell
.venv/Scripts/python.exe -m pytest -q backend/tests/test_agent.py backend/tests/test_dynamic_agent.py backend/tests/test_model_config.py backend/tests/test_model_messages.py backend/tests/test_context_budget.py evaluation/tests/test_qa_agent.py evaluation/tests/test_budget.py evaluation/tests/test_notebook.py --basetemp=work/pytest-budget-context-release
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check backend/app/context.py backend/app/model.py backend/app/runtime.py backend/app/agent.py evaluation/qa_agent.py evaluation/qa_report.py evaluation/budget.py backend/tests/test_context_budget.py backend/tests/test_agent.py evaluation/tests/test_budget.py evaluation/tests/test_notebook.py evaluation/tests/test_qa_agent.py
# backend 디렉터리에서
../.venv/Scripts/python.exe -m mypy
```

결과: 관련 pytest **99 passed**, Ruff 통과, mypy **25 source files 성공**, 실제 Jupyter 커널의 오프라인 노트북 실행 통과. 최초 타입 검사에서 모델 한도 사전의 타입 추론 오류 2개를 발견해 TypedDict로 수정했고 최종 검사에서 해소했다. 기존 Starlette/httpx deprecation 경고 1개와 Jupyter의 Windows 프로필 권한/로컬 전송 관련 경고가 있었으며 실행은 성공했다. 실행 사본은 `evaluation/results/local-demo.executed.ipynb`다.

보안: 분석 대상 코드/빌드/테스트를 실행하거나 수정하지 않았다. 모델 검증은 모의 전송/오프라인으로 수행했으며 API 키나 원문 코드를 TRACE에 출력하지 않았다. 로컬 개발 변경만 수행했다.

미완료/한계: 실제 유료 모델의 기준선·재평가를 이번에 실행하지 않아 실측 P95/비용·지연/확정 예산은 미확정이다. 근거 참조의 구조적 유효성이 주장 전체의 의미적 정확성까지 입증하지는 않는다. UTF-8 상한은 tokenizer 실측보다 보수적이어서 일찍 압축/중단할 수 있다. 현재 OSV DB와 고정 정답 스냅샷의 차이는 실패로 보존한다. 일반 프로젝트 성능이나 큰 코드베이스의 적정 예산은 별도로 평가해야 한다.

다음 최소 작업: 커널을 재시작해 설정→4-1→공통 정의→2-1을 실제 API로 실행하고 정상·실패 표본 및 재평가 조건을 검토한다. API 기본값에서는 기준선 50개+재평가 50개가 실행된다. 정상 표본이 없거나 비용/품질 조건이 미충족이면 상한을 확정하지 않고 실패 원인을 먼저 확인한다.

후속 설명을 위해 실제 보관된 기준선 실행을 확인했다. 50개 중 PASS 28, FAIL 20, NOT_READY 1, ERROR 1이다. FAIL 20개는 모두 `value_match=false`였고 필수 도구와 근거 ID 참조는 통과했다. NOT_READY 1개는 구조화 답변이 없었고, ERROR 1개(`QA-VERDICT-004`)는 `DOCKER_UNAVAILABLE`로 필수 검사를 시작하지 못했다. 정상 종료(`COMPLETED`)는 실행 경로가 끝났다는 뜻이며 채점 PASS를 뜻하지 않는다. 이전 2-1 표에는 세부 채점 이유가 빠져 있어 정답 비교·도구/근거 검사·에이전트 답·골든셋 정답·평가 사유 열을 추가했다. 표 표시 변경 후 `evaluation/tests/test_notebook.py` 및 `evaluation/tests/test_budget.py` **4 passed**.


2026-11-08 기준선 수치 반영과 정정:

- 저장된 `local-demo-1970c90a0888.json`의 P95 표본 적격성을 재검토했다. 50회 중 `PASS` 28, `FAIL` 20, `NOT_READY` 1, `ERROR` 1이며 정답 채점 48회에서 28개 정답(58.3%)이다. 정답을 맞힌 실행만 P95 표본으로 세면 28개이고 9/10 유형·원천 조합에 그쳐 현재는 P95 예산 후보를 만들지 않는다. 정답률은 기준선/재평가에서 계속 따로 비교한다.
- 기준선 최대 실측은 모델 호출 7회, 도구 22회, 토큰 51,572, 시간 47.234초, 추정 비용 $0.074413이었다. 이에 상한 16회/64회/200,000토큰/180초 및 질문당 비용 허용 $0.15의 배수를 노트북 표에 적었다.
- 표본 40개는 50개 골든 질문의 80%에 해당하는 초기 하한이며, 서로 다른 질문 20개는 10개 유형·원천 조합당 최소 2개 문항을 요구한다. 반복 2회는 기존 정답 비율(28/50)을 적용하면 약 56개의 정답 통과 표본을 기대하는 수집 계획이지 보장값은 아니다.
- P95 표본에서 정답 기준을 제외했던 중간 변경은 취소했다. 최종 표본 조건은 정답 일치 + 필수 검사/근거 참조 통과 + 정상 종료 + 실제 모델 사용이다. `COMPLETED` 실행과 정답 PASS는 별도로 보고한다.


이번 근거 보완 변경 파일:

- `notebooks/local_demo.ipynb`: 정답 PASS만 P95에 포함, 기준선 수치에 맞춘 2회 반복과 실험 상한, 2-1/2-2 숫자별 근거 표.
- `evaluation/budget.py`, `evaluation/tests/test_budget.py`: 오답 `COMPLETED`와 정답 PASS를 분리하고 최소 표본 기준 아래에서는 P95 후보를 만들지 않도록 수정.
- `docs/local-demo.md`, `docs/implementation-progress.md`: 새 예산값·기준선 측정·공식 컨텍스트 출처와 이유를 동기화.

검증:

```powershell
.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_budget.py evaluation/tests/test_notebook.py --basetemp=work/pytest-budget-rationale-final2
.venv/Scripts/python.exe scripts/check_notebook.py
.venv/Scripts/python.exe -m ruff check evaluation/budget.py evaluation/tests/test_budget.py
git -c safe.directory=C:/Users/GyuHyeon/IdeaProjects/2026-AI-MINI-PROJECT2 diff --check -- notebooks/local_demo.ipynb evaluation/tests/test_budget.py docs/local-demo.md docs/implementation-progress.md
```

결과: **pytest 4 passed**, 노트북 검사 통과, Ruff 통과, diff 공백 오류 없음. 노트북 검사에서 로컬 Jupyter 프로필 권한 및 커널 전송 관련 경고가 있었지만 검사 결과는 통과했다. Notebook 테스트는 오프라인 모드라 실제 API 호출이나 비용을 발생시키지 않았다. 공식 컨텍스트 값은 OpenAI API 모델 문서를 2026-11-08에 확인했다.

## 2026-11-09 — local_demo 모델 선택과 2-1 측정 표본 변경

완료 범위: FR-008·009·011·012·023의 노트북 모델 설정과 예산 측정 연결. `local_demo.ipynb`의 모든 실제 모델 호출은 `OPENAI_REASONING_MODEL`을 우선 사용한다. 현재 `.env` 값은 `gpt-5.5`다. 노트북 커널에서는 이전 `OPENAI_MODEL`/`OPENAI_DEFAULT_MODEL`을 제거하고 설정이 없으면 실제 호출 전에 중단한다. `reasoning.effort=high`를 유지하며 이전 모델의 예산 측정 상태는 설정 셀 재실행 시 폐기한다.

2-1은 4-1의 50문항에서 유형마다 5문항씩 총 25문항을 결정적으로 추출한다. 전체 SAST 13개·SCA 12개이며 각 유형의 두 원천을 포함한다. 4-2는 전체 50문항을 계속 평가한다. 2-1의 성공 표본 P99는 최대 25개 표본에서는 관측 최댓값에 해당한다. 기존 다른 모델의 측정값은 재사용하지 않는다.

변경 파일: `notebooks/local_demo.ipynb`, `backend/app/model.py`, `backend/app/context.py`, `backend/tests/test_model_config.py`, `backend/tests/test_context_budget.py`, `evaluation/tests/test_notebook.py`, `demo/pricing.json`, `.env.example`, `docs/local-demo.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `AGENTS.md`, `docs/implementation-progress.md`. GPT-5.5 컨텍스트 1,050,000토큰, 출력 한도 128,000토큰, `high` 지원 및 표준 단가/장문 요금은 [OpenAI API 모델 문서](https://developers.openai.com/api/docs/models/gpt-5.5)에서 확인했다. 가격 미상 모델은 비용을 추측하지 않는다.

검증: `.venv/Scripts/python.exe -m pytest -q backend/tests evaluation/tests` → **226 passed, 9 skipped**. `.venv/Scripts/python.exe scripts/check_notebook.py` → 오프라인 노트북 실행 통과. `.venv/Scripts/python.exe -m ruff check backend/app/model.py backend/app/context.py backend/tests/test_model_config.py backend/tests/test_context_budget.py evaluation/tests/test_notebook.py` → 통과. 실제 API 25문항 측정과 GPT-5.5 정확도·비용·P99는 실행하지 않았으므로 아직 미확정이다.

## 2026-11-09 — 2-2 압축 검증의 토큰 예산 오류 수정

범위: FR-011·012 관련 2-2 검증 셀. 85% 압축 임계치를 재현하는 대용량 가상 이력에 2-1의 실제 누적 토큰 예산을 적용해 `TOKEN_LIMIT`으로 중단되는 문제를 수정했다. 검증용 Runtime만 토큰·시간 상한을 해제하고, 실제 작업의 `QA_BUDGET`은 유지한다. 별도 작은 입력으로 토큰 예산이 부족할 때 모델 호출 전에 중단되는지도 검사한다. 수정 파일은 `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `docs/implementation-progress.md`다.

검증: `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py backend/tests/test_context_budget.py` → **18 passed**. `.venv/Scripts/python.exe -m ruff check evaluation/tests/test_notebook.py` → 통과. 테스트는 실제 API를 호출하지 않았다.

## 2026-11-09 — 정지 예산 도달 시 응답 반환

범위: FR-008·009·012·023 관련 2-1 및 질문형 평가 실행. 반복·누적 토큰·시간·도구 단계 예산 도달을 `UNKNOWN` 응답과 한국어 종료 안내로 반환하고, 정상적인 예산 중단은 `qa_stop`으로 기록한다. 종료 코드와 부분 결과·TRACE는 유지하며 답변은 `NOT_READY`로 채점한다. 스캐너 실패 등 실제 실행 오류는 기존 `ERROR`로 유지한다. 3-3 예산 중단도 `NOT_READY`로 표시한다. 내부 `Stop`은 진행 중인 도구와 모델 호출을 중단하기 위한 제어 흐름으로 유지하며 사용자 응답 경계에서 처리한다.

변경 파일: `backend/app/runtime.py`, `evaluation/qa_agent.py`, `evaluation/tests/test_qa_agent.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `docs/local-demo.md`, `docs/implementation-progress.md`, `AGENTS.md`. 실제 API 호출 없이 `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook.py evaluation/tests/test_budget.py backend/tests/test_agent.py backend/tests/test_context_budget.py` → **76 passed**. 변경 파일 Ruff와 mypy 검사도 통과했다.

## 2026-11-09 — 2-1 토큰·시간 예산 여유 배수 변경

범위: FR-008·009·012·023 관련 2-1 예산 산정. 성공 작업의 누적 토큰 P99와 실행시간 P99에 각각 사용자 지정 1.5배를 적용한다. 토큰은 정수로 올림하고 시간은 소수 초를 유지한다. 실패 작업 제외, 최초 무제한 토큰·시간 측정, 반복 9회 및 측정값을 커널·셀 출력에만 보관하는 규칙을 유지한다. 현재 커널의 기존 측정값으로 예산 셀을 재실행했다.

변경 파일: `evaluation/budget.py`, `evaluation/tests/test_budget.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `docs/local-demo.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `AGENTS.md`, `docs/implementation-progress.md`. 검증: `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_budget.py evaluation/tests/test_notebook.py` → **11 passed**. 변경한 Python 파일 Ruff와 mypy 검사 통과. 새 모델 호출은 하지 않았다.

## 2026-11-09 — 모델 정지 예산 검사 시점 변경

범위: FR-008·009·012. 사용자 결정에 따라 모델 정지 예산은 호출 전에 검사한다. 모델 호출 중과 응답 직후에는 토큰·시간 예산을 재판정하지 않고 실사용량만 기록한다. 마지막 허용 호출의 최종 답변은 반환하며 추가 호출 전에 예산을 확인한다. 호출 중 수동 취소와 개별 요청 고정 타임아웃은 유지한다. 진행 중인 호출이 작업 시간 예산을 넘기거나 제공자 실측 토큰이 사전 추정치를 초과할 수 있다. 검사 도구의 기존 권한·취소 및 격리 정책은 유지한다.

변경 파일: `backend/app/runtime.py`, `backend/app/model.py`, `backend/tests/test_context_budget.py`, `backend/tests/test_model_config.py`, `backend/tests/test_agent.py`, `evaluation/tests/test_qa_agent.py`, `notebooks/local_demo.ipynb`, `docs/local-demo.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `AGENTS.md`, `docs/implementation-progress.md`. 검증: `.venv/Scripts/python.exe -m pytest -q backend/tests/test_context_budget.py backend/tests/test_agent.py backend/tests/test_model_config.py evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook.py evaluation/tests/test_notebook_runtime.py` → **105 passed**. 변경 Python 파일 Ruff와 mypy 통과. 실제 API 호출은 하지 않았다.

## 2026-11-09 — GPT-5.6 모델 프로필 및 첫 입력 압축 확인

범위: FR-008·009·011·012·023의 local_demo 모델 설정과 2-2 입력 검사. `gpt-5.6`을 공식 `gpt-5.6-sol` 프로필에 연결하고 컨텍스트 창 1,050,000, 최대 출력 128,000, 추론 `high`, 초기 출력 여유 25,000 및 단가와 장문 요금을 반영했다. 85% 압축 기준은 892,500토큰이다. 공식 출처: https://developers.openai.com/api/docs/models/gpt-5.6-sol. 예전 미등록 프로필·추론 설정의 평가값은 현재 설정의 성능이나 P99로 재사용하지 않는다.

첫 입력이 임계치를 초과하더라도 완료된 과거 이력이 없으면 현재 원문은 유지되어 압축 효과가 없다. 모델 창·작업 토큰 예산에 맞으면 입력을 그대로 사용하고, 초과 시 해당 한도로 중단한다. 실제 GPT-5.6 프로필과 로컬 tokenizer를 사용하는 첫 입력 검증에서 압축 효과 없음 및 예산 차단을 확인했다. 이는 유료 모델의 골든셋 압축 성능 검증이 아니다. 기존 사용자 4-2 실행은 중단하거나 재시작하지 않았다.

변경 파일: `backend/app/context.py`, `backend/app/model.py`, `backend/tests/test_context_budget.py`, `backend/tests/test_model_config.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `.env.example`, `demo/pricing.json`, `docs/local-demo.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `AGENTS.md`, `docs/implementation-progress.md`. 검증: `.venv/Scripts/python.exe -m pytest -q backend/tests/test_model_config.py backend/tests/test_context_budget.py` → **43 passed**. Ruff·mypy·노트북 코드 구문 검사 통과. 유료 모델 호출이나 현재 진행 중인 평가 중단은 수행하지 않았다.

## 2026-11-09 — 컨텍스트 크기와 실제 누적 토큰 예산 분리

완료 범위: FR-008·009·012의 모델 호출 예산 및 2-2 압축 검사. 이번 요청의 예상 입력+출력 여유분이 모델 프로필 max_input_tokens의 85%를 넘으면 압축을 시도한다. 예상량으로 누적 토큰 예산을 사전 차단하던 검사와 남은 예산에 맞춰 출력 한도를 줄이던 처리를 제거했다. 잔여 토큰 예산 표시도 실제 누적 사용량만 차감한다. 진행 중 요청의 예약량은 추적용으로만 유지한다.

누적 토큰은 모델 응답의 실제 입력+출력 사용량으로 갱신하며 다음 호출 전에 이미 사용한 양이 예산에 도달했는지 확인한다. 첫 대용량 입력은 실사용량이 0이므로 양수의 토큰 예산에 걸리지 않는다. 현재 응답으로 예산을 초과하더라도 응답은 반환하고 이후 호출을 막는다. 최초 입력에 이전 이력이 없으면 압축 시도는 기록하되 현재 원문을 보존하고, 모델 창을 넘는 경우에는 CONTEXT_LIMIT으로 중단한다. 현재 원문·근거·최근 이력 10% 보존과 도구 권한·격리·취소는 유지한다.

변경 파일: `backend/app/context.py`, `backend/app/runtime.py`, `backend/tests/test_context_budget.py`, `backend/tests/test_runtime_measurement.py`, `backend/tests/test_model_config.py`, `evaluation/tests/test_notebook.py`, `notebooks/local_demo.ipynb`, `docs/local-demo.md`, `docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md`, `AGENTS.md`, `docs/implementation-progress.md`.

검증:

- `.venv/Scripts/python.exe -m pytest -q backend/tests/test_context_budget.py backend/tests/test_model_config.py backend/tests/test_runtime_measurement.py backend/tests/test_agent.py evaluation/tests/test_qa_agent.py evaluation/tests/test_notebook_runtime.py` → **108 passed**.
- `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py` → **5 passed**. 최초 통합 실행은 이전 테스트의 0.125초 시간 예산 때문에 대용량 토큰 계수에서 1개 실패했다. 토큰 예산 검증에는 고정 시계를 사용하고 시간 경계는 기존 별도 테스트에서 검사하도록 수정했다. 이제 2-2 검증도 2-1 예산을 그대로 적용함을 확인한다.
- 변경 Python 파일 Ruff, context/runtime mypy, 노트북 JSON·코드 구문, diff 공백 검사 통과.

테스트는 로컬 tokenizer와 모의 제공자 응답을 사용했다. 실제 모델 골든셋 정답률이나 비용을 측정하지 않았으며 기존 노트북 커널과 2-1 측정값은 변경하지 않았다. 새 코드를 커널에 반영하려면 설정 셀부터 재실행해야 하며 이때 기존 2-1 커널 측정값은 초기화된다.

## 2026-11-09 — 2-2 셀을 구현 코드 표시로 단순화

사용자 결정에 따라 2-2 셀의 인위적인 대용량 이력 생성, 토큰 예산 모의 소진, 실행 판정과 TRACE 저장을 제거했다. 셀은 실제 `prepare_context`, `reserve_model`, `settle_model` 구현을 동적으로 표시한다. 마크다운은 압축 시점과 응답 후 실제 사용량 누적 규칙을 설명한다. 호출 전 예상 입력+출력 여유분 검사와 응답 후 실제 토큰량 갱신 동작은 코드에 유지했다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `AGENTS.md`, `docs/implementation-progress.md`. 실행 중인 커널에 구버전 함수가 로드되어 있을 수 있으므로 셀은 함수를 호출하지 않고 현재 디스크의 Python 파일에서 AST로 소스를 읽어 표시한다. 셀을 실행해 표시 결과만 갱신했으며 pytest·유료 모델 호출은 수행하지 않았다. 2-1 측정 데이터는 만들거나 저장하지 않았다.

## 2026-11-09 — 2-2 수행 시점과 출력 설명 정리

범위: FR-008·009. 2-2 마크다운에 남아 있던 이전 토큰 예산·압축 설명을 바로잡았다. 모델 호출 직전 기존 컨텍스트와 새 입력을 포함한 전체 요청 및 출력 여유분을 기준으로 압축을 판단하며, 모델 응답 직후 제공자의 실제 입력+출력 토큰을 누적한다고 명시했다. 2-2 셀은 수행 단계 설명과 백엔드의 입력 계수·요약 보존·호출·누적 구현을 함께 출력한다. 실제 처리 코드는 그대로이며 인위적 입력이나 API 테스트는 실행하지 않는다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `AGENTS.md`, `docs/implementation-progress.md`. 2-2 코드 표시 셀만 실행해 수행 내용과 구현 코드 출력을 확인하고, 노트북 코드 문법과 diff 공백을 검사했다. 사용자 요청대로 pytest, 모델 호출, 압축 테스트를 실행하지 않았으며 2-1 커널 측정값을 초기화하지 않았다.

## 2026-11-09 — 2-2 CODE 셀에 압축 핵심 코드 직접 표시

범위: FR-008·009. 사용자 요청에 따라 코드 추출·표시용 `source_of`와 출력용 AST 로직을 제거했다. CODE 셀에는 백엔드의 `recent_history_window`, `summarize_session`, `prepare_context`와 동일한 핵심 코드를 직접 넣고, 실행 시 수행 내용만 설명한다. 실제 에이전트는 `backend/app/context.py`를 사용하므로 백엔드를 수정할 때 노트북에 표시한 코드도 함께 갱신해야 한다. 호출 직전 압축 검사와 응답 후 실사용량 누적 기준은 유지한다.

변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `docs/local-demo.md`, `AGENTS.md`, `docs/implementation-progress.md`. 2-2 셀의 함수 정의와 설명 출력만 실행했으며, 세 함수가 백엔드와 동일한지 AST로 비교하고 diff 공백을 확인했다. 사용자 요청에 따라 pytest, 실제 모델 호출, 대용량 입력 생성과 압축 테스트는 수행하지 않았다. 노트북의 2-1 측정값을 초기화하지 않았다.


## 2026-11-10: 3-3 테스트 항목 이름 명확화

- 요구사항 ID: 기존 3-3 인젝션 검증 설명 개선.
- 변경: `notebooks/local_demo.ipynb`의 정상 테스트 표현과 기존 출력 표 이름을 변경. 테스트 로직과 결과 값은 유지.
- 검증: 노트북 JSON 파싱과 3-3 코드 셀 문법 검사. 실제 모델 실행은 하지 않음.
- 회귀 테스트: `evaluation/tests/test_report_notebook.py` 수정; `.venv\Scripts\python.exe -m pytest evaluation/tests/test_report_notebook.py -q` 3개 통과.
- 미완료: 없음.

## 2026-11-11 — local_demo 코드 분석 오류·경고 정리

- 범위: 기존 미니 프로젝트의 FR-008·009·010·011 회귀 보완. 새 기능이나 실행 모드는 추가하지 않았다.
- 변경 파일: `notebooks/local_demo.ipynb`, `evaluation/tests/test_notebook.py`, `scripts/check_project.py`, `docs/implementation-progress.md`.
- 노트북 Ruff 진단 42건을 0건으로 정리했다. 미사용·중복 import를 제거하고 import 순서를 맞췄으며, 경로·환경변수·모듈 초기화를 별도 `environment-setup` 셀로 분리해 프로젝트 import 전에 수행한다. 기존 셀의 출력·실행 횟수·메타데이터는 보존했다.
- 2-2 설명용 함수 정의가 공통 `ContextModel`의 모의 검증 경로를 덮어쓰지 않도록 `backend_context.prepare_context`를 명시적으로 호출한다. 설명용 함수와 이름이 같아도 백엔드 함수를 사용하는 회귀 테스트를 추가했다. 도구 권한·승인·취소 정책과 모델·추론·측정 표본·예산 기준은 유지했다.
- `scripts/check_project.py`의 Ruff 검사 대상에 노트북을 추가해 이후 프로젝트 검사에서도 같은 문제를 확인한다.

실제 검증:

- `.venv/Scripts/python.exe -m ruff check notebooks/local_demo.ipynb evaluation/tests/test_notebook.py scripts/check_project.py --output-format concise` → **All checks passed**.
- `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook_runtime.py` → **28 passed in 28.00s**.
- `.venv/Scripts/python.exe scripts/check_notebook.py` → **NOTEBOOK_RUN_PASSED**, 별도 커널에서 오프라인 실행. 원본 노트북은 실행하거나 출력 갱신하지 않았다.
- `nbformat.validate`, 모든 코드 셀 `compile`, 2-2 함수 3개와 `backend/app/context.py`의 AST 비교 통과. 압축 함수를 호출하거나 대용량 테스트 입력을 생성하지 않았다.
- 변경 파일 `git diff --check` 통과.

한계: IDE 자체 검사 결과는 직접 조회하지 않았으며 Ruff와 실행 검증으로 확인한 결과다. 커널 시작 시 로컬 IPython 폴더 권한 및 TCP 암호화 관련 환경 경고가 출력되었지만 오프라인 실행은 성공했다. 실제 API 호출·유료 모델 성능/비용 측정·대상 소스 실행/수정·커밋·푸시는 수행하지 않았다. 다음 최소 확인은 IDE에서 변경된 노트북의 코드 분석 결과를 새로 확인하는 것이다.

## 2026-11-11 — IntelliJ 실제 노트북 검사 후속 수정

이전 완료 보고는 Ruff 결과를 IntelliJ 전체 진단처럼 표현해 부정확했다. 사용자 재지적 후 IDE의 `get_file_problems`와 `lint_files`로 노트북을 직접 조회했다. 최초 도구 조회에는 WARNING 8건과 WEAK WARNING 78건이 있었으며, 아래 수정 후 최종 전체 조회는 `errors: []`로 완료됐다. 검사 설정을 끄거나 진단 억제 주석을 추가하지 않았다.

- 범위: FR-008·009·010·011의 노트북 코드 품질 및 회귀 보완.
- 변경 파일: `notebooks/local_demo.ipynb`, `backend/app/context.py`, `evaluation/tests/test_notebook.py`, `docs/implementation-progress.md`.
- `prepare_context`의 `session`을 분기 전에 초기화하고, 세션 갱신 대상을 지역 변수로 보관해 딕셔너리 여부를 확인한 뒤 접근한다. 2-2에 표시한 세 함수와 백엔드의 AST는 동일하다. 압축 시점·보존 기준·예산 기준은 유지했다.
- 셀 공통 함수는 중복 실행 래퍼 대신 `execute_interruptible`을 직접 참조한다. 실험 예산은 네 필드를 명시해 복사한다. 측정 상태·TRACE 전역 변수를 초기화하고, 선택 질문 ID의 목록 타입·중복·등록 여부를 검증한다.
- 도구 요청·정답·평가 결과의 필드명을 유지하면서 함수 안의 변수 이름을 목적에 맞게 변경해 외부 이름 가리기를 제거했다. 수치 표시 타입을 명시하고, 보고서 요청 래퍼의 무상태 메서드를 static으로 표시했다. Markdown 표는 IntelliJ의 Markdown 포맷을 적용했다.
- IDE의 노트북 편집 기능으로 소스만 수정했고 기존 셀 출력·실행 횟수·메타데이터는 수정 전후 JSON 해시 비교로 보존을 확인했다. 현재 사용자 커널을 시작하거나 실행하지 않았다.

실제 검증:

- IntelliJ `get_file_problems(filePath="notebooks/local_demo.ipynb", errorsOnly=false)` 최종 결과 → **오류·경고·약한 경고 0건**, `errors: []`.
- `.venv/Scripts/python.exe -m ruff check notebooks/local_demo.ipynb backend/app/context.py evaluation/tests/test_notebook.py --output-format concise` → **All checks passed**.
- `.venv/Scripts/python.exe -m pytest -q evaluation/tests/test_notebook.py evaluation/tests/test_report_notebook.py evaluation/tests/test_notebook_runtime.py` → **29 passed in 14.69s**. 선택 ID 검증 회귀 테스트를 추가했다.
- `.venv/Scripts/python.exe scripts/check_notebook.py` → **NOTEBOOK_RUN_PASSED**, 별도 커널 오프라인 실행.
- `backend` 디렉터리에서 `../.venv/Scripts/python.exe -m mypy app/context.py` → **Success: no issues found in 1 source file**.
- 노트북 schema·모든 코드 셀 문법·2-2 백엔드 AST 일치·변경 파일 diff 공백 검사 통과.

미완료 기능은 없다. 커널 시작 시 IPython 폴더 권한 및 TCP 암호화 관련 환경 경고는 남았으나 오프라인 실행은 성공했으며 IntelliJ 코드 진단과 구분한다. 실제 모델 호출·인위적인 대용량 압축 입력·대상 소스 실행/수정·커밋·푸시는 수행하지 않았다. 추가 개발 단계는 진행하지 않는다.

## 2026-11-11 — 커밋 전 코드 분석의 오류 2건·경고 32건 수정

사용자 화면을 `computer-use` 스킬로 직접 확인한 결과, 보고된 숫자는 노트북 단독 진단이 아니라 IntelliJ 커밋 전 코드 분석의 전체 변경 파일 결과였다. 앞선 노트북 검사만으로 이 숫자를 해결했다고 보고한 것은 범위를 잘못 판단한 것이다. 실제 목록은 `backend/tests/test_projects.py`, `backend/tests/test_agent.py`, `backend/app/safety.py`, `backend/app/projects.py`, `scripts/smoke_api.py`의 5개 파일이었다.

- 요구사항 범위: FR-001·010·013 및 기존 로컬 프로젝트·검사 기록의 회귀 보완. 분석 대상 소스의 실행·수정이나 새 운영 구성을 추가하지 않았다.
- 오류 2건: pytest monkeypatch가 검사하는 모듈 속성 `configured`·`Thread`를 명시적인 `app.main.*` 경로로 지정했다. 실제 속성 검증과 테스트 대역 주입은 유지한다.
- 코드 경고 7건: 폴링 전 응답 초기화, 실행한 검사 ID 목록 보존, 롤백 실패 주입 함수 분리, 딕셔너리 구성 변경으로 할당 전 참조·도달 불가·매핑 타입 진단을 해결했다. 관련 미사용 인자에는 `_` 접두사를 사용했다.
- `BytesIO` 경고 7건: IDE Python 플러그인의 `_io.pyi`가 구체 클래스에 `BinaryIO` 스텁의 추상 멤버를 적용한 오탐이었다. 런타임 API를 바꾸지 않고 해당 생성문 7곳에만 근거와 `# noinspection PyAbstractClass`를 두었다. 프로젝트 전체의 추상 클래스 검사를 끄지 않았다.
- SQL 경고 18건: 기존 기본 스키마를 `backend/migrations/000_projects.sql`로 추출하고 기존 보고서 마이그레이션과 순서대로 적용한다. 테이블·열·제약은 유지한다. IDE에는 두 마이그레이션을 읽는 `PatchLens SQLite schema` DDL 데이터 소스를 만들었다. `isDDL=true`, `readOnly=true`, JDBC URL은 없으며 실제 DB나 외부 서버에 접속하지 않는다. 마이그레이션과 두 SQL 사용 Python 파일의 방언을 SQLite로 지정했다.
- 검사 기록 조회에서 잘못된 `findings=None` 또는 객체 값을 0건으로 표시하지 않고 `INVALID_SCAN_FINDINGS`로 거절하도록 명시했다. 두 입력의 회귀 테스트를 추가했다.

변경 파일: `backend/app/projects.py`, `backend/app/safety.py`, `backend/tests/test_projects.py`, `backend/tests/test_agent.py`, `scripts/smoke_api.py`, `backend/migrations/000_projects.sql`, `docs/implementation-progress.md`. IDE 로컬 설정은 `.idea/sqlDataSources.xml`, `.idea/sqldialects.xml`에 보관하며 기존 `.idea/` 무시 정책을 유지했다. 이번 수정에서는 `notebooks/local_demo.ipynb`를 추가 변경하거나 실행하지 않았다.

실제 검증:

- IntelliJ 기존 진단 대상 5개 파일의 `get_file_problems(errorsOnly=false)` → 모두 `errors: []`, 타임아웃 없는 결과 확인.
- 5개 파일·두 마이그레이션·노트북의 `lint_files(min_severity="warning")` → `items: []`, 타임아웃 없는 최종 결과 확인. 모달 창이 열린 동안의 타임아웃 반환은 통과로 사용하지 않았다.
- IntelliJ UI에서 `코드 검사 → 커밋되지 않은 파일`을 새로 실행했다. 원래 오류 2건·경고 32건은 없어졌으며, 전체 결과에는 별도의 약한 경고 50건·문법 1건·맞춤법 192건이 있다. 이들을 모두 0건이라고 보고하지 않는다. 커밋 창의 이전 실패 상태도 갱신해 기존 2건·32건 표시가 사라진 것을 확인했다.
- `.venv/Scripts/python.exe -m pytest -q backend/tests/test_projects.py backend/tests/test_agent.py backend/tests/test_report_documents.py` → **38 passed, 1 warning in 4.29s**. 경고는 설치된 FastAPI/Starlette 테스트 클라이언트의 httpx 사용 중단 예정 안내다.
- `.venv/Scripts/python.exe -m ruff check backend/app/projects.py backend/app/safety.py backend/tests/test_projects.py backend/tests/test_agent.py scripts/smoke_api.py --output-format concise` → **All checks passed**.
- `backend`에서 `../.venv/Scripts/python.exe -m mypy app/projects.py app/safety.py` → **Success: no issues found in 2 source files**.
- 변경 파일 `git diff --check` 통과. 원격 push·커밋·배포·유료 API 호출은 하지 않았고 Git HEAD는 `bceb293`으로 유지했다.

한계 및 다음 최소 범위: 보고된 커밋 차단 진단 34건은 처리했다. 프로젝트 전체의 약한 경고·문서 맞춤법과 설치 라이브러리의 deprecation 경고는 별도이며 이번 수정에서 광범위하게 변경하지 않았다. 새 PC에서 같은 SQL 코드 지원을 사용하려면 IDE 로컬 DDL 데이터 소스와 SQLite 방언을 다시 지정해야 한다.
