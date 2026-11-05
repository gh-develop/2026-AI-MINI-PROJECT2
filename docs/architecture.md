# 미니 프로젝트 구조

React 프로젝트 대시보드 → FastAPI → 로컬 프로젝트 카탈로그/검사 기록 → Runtime/Policy → 고정 계획 실행 → 분석/검토 → 보고서.
프로젝트·ZIP·보고서는 SQLite 파일에 보관한다. 실행 중 Runtime과 취소 플래그는 메모리에 유지한다. 작업 큐, 장기기억, 멀티에이전트는 없다.

- Projects: app/projects.py. 기본 프로젝트 4개 시드·삭제 보호, 사용자 ZIP 저장, 프로젝트별 검사 이력. 재시작 중단 상태 복구.
- UI: 프로젝트 목록·검색·유형 필터, 이슈 목록, 프로젝트별 파일 미리보기·검사 이력·정보, 별도 평가/시연 페이지.

- Runtime: app/runtime.py. 호출 전 예산, 정지 상태, 재시도, TRACE.
- ToolRegistry/Policy: 등급·고정 도구명·승인·private consent 검사. 동적 셸/수정 도구 없음.
- Session: 구조화된 findings/dependencies/reviews와 호출별 최소 컨텍스트.
- Context: app/context.py. 필수 참조 유지, 원문 제외, 과대 컨텍스트 명시적 보류.
- Scanner: 비루트·네트워크 없음·읽기 전용·메모리/CPU/PID 제한의 Semgrep 컨테이너.
- Model: app/model.py. 고정 Responses endpoint, store=false, 제한 출력/시간, 실제 usage 정산.
- Evaluation: expected/oracle은 evaluation/runner.py만 읽고 candidate에는 build_input/fixture만 전달한다.
- Approval: app/approval.py. scan ID/내용 SHA-256/만료/단일 사용 티켓. 승인 전 다운로드 없음.

자세한 결정·발표 근거는 presentation-guide.md, 지원 범위는 mini-project-scope.md를 참고한다.
