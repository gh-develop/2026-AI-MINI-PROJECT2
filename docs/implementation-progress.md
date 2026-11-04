# 구현 진행 기록

## Phase 0 — 원격 전용·DB 제외

2026-11-04 사용자 요청에 따라 FastAPI/React와 평가 준비 체계만 구현한다. 원본 명세의 DB 요구는 docs/phase0-scope.md에 범위 변경으로 기록했다.

### 구현한 기반

- 기본 health API와 상태 확인 화면. FR-007의 기본 화면 기반만 해당하며 결과 UI 전체는 미완료.
- FR-011/FR-022: 60개 계획 계약(20/20/10/10), 영역별 스키마, PENDING_REVIEW 및 DRAFT 해시 잠금 파일, 검수 절차.
- FR-023: manifest 파서·준비 상태 검증·입력 전용 DTO 및 CLI 골격. 실제 탐지 채점·지표 집계는 미구현.
- FR-024: A/B/C의 명령/출력 골격만 준비. 실제 실험 완료가 아님.
- 실제 fixture: 0/60. 검수 완료: 0/60. 실제 후보 실행: 0. 실제 골든셋 PASS: 0.

### 검증 상태

GitHub Actions 실행 전. 명령 정의·기대값은 테스트 결과가 아니다. 원격 실행이 끝나면 실제 명령·성공/실패와 링크를 추가한다.

### 변경 파일

backend/app/main.py 및 health 테스트, frontend 기본 화면·계약 테스트, evaluation/schema.py·validation.py·cli.py와 60개 manifest·검수/잠금 자료·테스트, README/환경 예시/기본 검증 명령/CI/범위 문서.

### 보안·범위

- 대상 저장소 수집·실행·수정·PR·배포·외부 AI 전송 기능은 없다.
- 준비 상태 검증은 파일을 읽고 해시만 계산하며 분석 대상 코드를 실행하지 않는다.
- 경로 이탈·링크를 거부하고 입력 DTO에서 정답/검수 필드를 제외한다. 향후 분석기의 전체 샌드박스 보장은 아직 아니다.
- 문서·테스트의 테스트용 식별자는 실제 CVE나 검수 결과로 표시하지 않는다.
- 로컬에서는 사용자 변경 전 도구 설치 준비물이 만들어졌지만 구현 소스는 만들지 않았다. 원격 전용 지시 이후 개발 변경은 원격 저장소에만 수행한다.

### 남은 작업

실제 fixture·스냅샷·사람 검수·고정 해시, 입력 수집과 SAST/SCA, 하네스·가드레일, 실제 채점과 A/B/C 비교는 이후 단계다. Phase 0 테스트가 통과해도 전체 P0 완료가 아니다.

### 첫 원격 검증 — 실행 41841320552

- python -m pytest: 26 passed / 1 failed. 임시 JSONL 생성의 줄바꿈 누락으로 중복 ID 검사가 아닌 JSON 파싱 오류가 발생했다. 테스트 입력 생성기를 수정한다.
- npm install: TypeScript 7.0.2와 typescript-eslint 8.72.1의 peer 범위 불일치로 ERESOLVE. 호환되는 TypeScript 5.9.3으로 고정한다.
- 이후 린트·타입·빌드는 이 실행에서 수행되지 않았다. 재실행 결과를 별도로 기록한다.

### 두 번째 원격 검증 — 실행 41841599335

- python -m pytest: 27 passed / 1 라이브러리 deprecation warning.
- 프런트 npm 설치, ESLint, TypeScript, Vitest(3 passed), production build 통과.
- Ruff는 문자열 연결·import 포맷 등 5건을 보고했다. 해당 코드를 수정하고 다음 실행에서 재검증한다. mypy/CLI/API boot는 이 실행에서는 아직 수행되지 않았다.
- 원격에서 해결한 의존성을 requirements.lock.txt/package-lock.json에 고정한다.
