# Phase 0 구조

React → Vite /api proxy → FastAPI /api/v1/health.

DB·작업 큐·분석 실행기·외부 LLM이 없는 최소 골격이다. 현재 health는 API 프로세스의 생존만 나타내며 스캐너/LLM 준비 완료를 의미하지 않는다.

평가기는 API와 별도 CLI다. manifest/expected/oracle은 평가기만 읽고 build_input이 입력 전용 객체를 만든다. 검증기 준비 상태 PASS와 후보 탐지 PASS는 다른 판정이다. 실제 후보 실행·채점·OS 격리는 이후 단계에서 연결한다.

참고자료의 결과/궤적 분리, 필수 참조 보존, 입력/출력·캐시 비용 구분을 이후 계약으로 채택한다. 현재 TRACE와 비용을 발생한 것처럼 만들지 않는다.
