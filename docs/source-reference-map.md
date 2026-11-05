# 실제 읽은 강의 원문과 적용 위치

기준 경로: \\wsl.localhost\Ubuntu-22.04\home\ubuntu\work\kosa-ict-genai-2026-hyundai\src\exercise\suintyu
원문과 노트북 셀을 읽었으며 노트북 코드는 실행하거나 수정하지 않았다.

| 원문 | 직접 확인한 부분 | 프로젝트에 적용 |
|---|---|---|
| day10/mini_project_week2.txt | 구조/하네스/가드레일/태스크·TRACE의 네 요구 | mini-project-scope, presentation-guide |
| day06/1. agent_loop.ipynb | run, run_budgeted, trace | Runtime 정지/사용량/도구 오류 처리 |
| day07/4. planning.ipynb | make_plan, execute, plan_execute, trial | 허용 단계 계획과 구조화 결과, 에이전트 비교 |
| day08/9. topologies.ipynb | solo_peak/total, peaks/totals, 의존 단계 | 멀티에이전트 생략 근거 |
| day08/5. harness_core.ipynb | CONFIG, call_tool, run, with_config | Budget·Runtime·Policy·Session·Trace 경계 |
| day07/3. context_engineering.ipynb | compact/read_offload/read_span/search/show | 원문 제외·필수 근거 보존 payload |
| day07/3-1. context_and_cache.ipynb | dollars/trial/summarize/compact_batch | 일반/캐시 입력/출력 별도 계산, 요약 비용 가정 금지 |
| day06/2. tool_design.ipynb | inside_corpus, registry_gated, requested, capped | 경로/대상/크기 검증과 실행 전 게이트 |
| day10/14. guardrails.ipynb | GRADE/GATED, input_gate, call_tool, PAYLOADS | 등급, 승인 티켓, 강제 악성 호출 회귀 실험 |
| day10/15. agent_eval.ipynb | TASKS, grade_result/trajectory, evaluate, check | 결과·궤적 분리, task 단위 비용/지연 추가 |

강의의 호출 후 예산 검사 대신 프로젝트는 호출 전에 예약한다. 승인 bool은 모델이 제공하지 못하도록 UI 티켓으로 바꾸었다. 토큰 총량에 입력 단가만 곱하는 단순 예시는 사용하지 않고 실제 usage/캐시/출력과 단가 미확인 상태를 구분한다.

공식 구현 문서:
- Responses: https://developers.openai.com/api/docs/guides/text
- Function calling: https://developers.openai.com/api/docs/guides/function-calling
- Semgrep: https://docs.semgrep.dev/semgrep-ci/sample-ci-configs
- OSV: https://google.github.io/osv.dev/post-v1-query/
- Log4j: https://logging.apache.org/security.html
- Reviewed GHSA: https://github.com/advisories/GHSA-jfh8-c2jp-5v3q
