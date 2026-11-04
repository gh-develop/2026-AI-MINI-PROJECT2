# 2026-AI-MINI-PROJECT2 — VulnGuard AI

보안 점검 에이전트 미니 프로젝트입니다. **현재 Phase 0**이며 분석 기능이 아니라 API·화면·평가 데이터 검수의 기반을 준비했습니다.

## 이번 범위

최신 사용자 요청으로 DB·마이그레이션·운영 배포 구성을 제외했습니다. [범위 결정](docs/phase0-scope.md), [개발 명세서](docs/VULNGUARD_AI_CODEX_DEVELOPMENT_SPEC.md), [개발 지침](AGENTS.md), [참고자료](docs/reference-material.md), [진행 기록](docs/implementation-progress.md)을 확인하세요.

- FastAPI GET /api/v1/health, 실제 응답을 확인하는 React/TypeScript 화면.
- 60개 골든셋 **계약**: SAST20/SCA20/하네스10/가드레일10.
- 스키마·검수/해시 준비 상태 검증기와 입력/정답 제외 경계.
- **실제 fixture/스캐너/OSV/LLM/실행 채점은 미구현**. 60개 모두 NOT_READY이며 분석 PASS가 아닙니다.
- 분석 대상 소스 실행·수정, PR 생성·배포 기능은 없습니다.

## 개발 환경

Python 3.11 이상(권장 3.12), Node.js 22.12 이상(권장 24 LTS), npm이 필요합니다. API 키와 DB는 필요하지 않습니다.

Windows PowerShell, 저장소 루트에서:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
Copy-Item .env.example .env
cd frontend
npm ci --ignore-scripts
cd ..
```

Linux/macOS에서는 python3 -m venv .venv 후 .venv/bin/python을 사용합니다. .env는 버전 관리하지 않으며 이번 단계에는 비밀값을 채우지 않습니다. 의존성 잠금 파일이 제공된 경우 그 파일을 사용한 설치를 우선합니다.

## 실행

두 터미널에서 각각 실행합니다.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm run dev
```

UI: http://127.0.0.1:5173 · API: http://127.0.0.1:8000/api/v1/health · API 문서: http://127.0.0.1:8000/docs.
각 터미널의 Ctrl+C로 종료합니다. 포트는 API 명령의 --port, Vite의 --port 및 API_PORT 환경변수로 맞춥니다.

Phase 0은 URL 입력·ZIP 업로드·분석 버튼을 제공하지 않습니다. API 연결 정상 표시는 분석 준비 완료를 뜻하지 않습니다.

## 기본 검증

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check backend/app backend/tests evaluation scripts/check_phase0.py
cd backend
..\.venv\Scripts\python.exe -m mypy
cd ../frontend
npm run lint
npm run typecheck
npm test
npm run build
```

테스트는 이 개발 코드만 검사하며 실제 외부 API·유료 LLM·분석 대상 코드를 실행하지 않습니다.

## 골든셋과 검수

[SCHEMA.md](evaluation/golden/SCHEMA.md), [검수 기록](evaluation/golden/review_log.md)을 먼저 읽으세요.

```powershell
.\scripts\evaluate.ps1 golden-list
.\scripts\evaluate.ps1 golden-validate
.\scripts\evaluate.ps1 run -Task SAST-001
.\scripts\evaluate.ps1 compare
.\scripts\evaluate.ps1 report
```

공통 명령은 python -m evaluation.cli golden-validate/run/compare/report입니다. make가 있으면 make golden-validate, make eval TASK=SAST-001, make eval-compare, make eval-report를 사용할 수 있습니다.

**종료 코드 2는 현재 예상되는 NOT_READY입니다.** 실패를 숨기기 위해 0으로 바꾸지 않습니다. golden-validate의 PASS는 준비 상태 검사만 뜻하며, run/compare는 실행기 미구현으로 모두 NOT_READY입니다. A/B/C 실제 비교 성능·정확도·비용·지연은 아직 없습니다.

실제 fixture 작성 → 독립 검수(또는 근거를 기록한 1인 검수) → 파일/스냅샷 해시 고정 → 준비 상태 검증 → 별도 후보 실행/채점 순서로 확장합니다. 정답은 평가기만 읽고 build_input으로 정답/검수 정보를 제외합니다. OS 격리는 향후 구현입니다.

## 원격 검증

GitHub Actions가 API 테스트, 평가 계약 테스트, Ruff/mypy, 프런트 lint/typecheck/test/build와 Phase 0 NOT_READY 상태를 확인합니다. 테스트 통과 개수와 실제 골든셋 통과 개수는 별도로 [진행 기록](docs/implementation-progress.md)에 보고합니다.
