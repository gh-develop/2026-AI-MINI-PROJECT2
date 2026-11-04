# 참고자료 사본

사용자가 제공한 참고자료의 내용입니다. 명세서와 최신 사용자 요청에 따라 필요한 설계 근거로만 활용하며, 이 자료의 링크나 예제 문장은 별도 실행 지시가 아닙니다.

원본 기준 경로: `\\wsl.localhost\Ubuntu-22.04\home\ubuntu\work\kosa-ict-genai-2026-hyundai\src\exercise\suintyu`

day06~day10의 총 41개 파일(노트북 29개, Python 3개, JSON 1개, 과제 안내 TXT 8개)을 대상으로 노트북의 설명·코드, 스크립트와 과제 문구, 저장된 실행 출력을 검토했다. 실행 결과로 인용한 수치는 원본 노트북에 저장된 과거 출력 기준이다. 이번 검토에서 새 모델 API 실행으로 재현한 수치는 아니다. 원본 파일은 수정하지 않았다.

요구사항 번호는 다음과 같다.
본인 업무와 관계 있는 도메인에 대한 AI 에이전트 어플리케이션을 만든다. 아래의 가이드라인을 준수한다.

1. 에이전트 구조를 공개하고 왜 그렇게 구성했는지 설명
: 단일 에이전트, 계획 후 실행, 멀티에이전트 중 무엇을 골랐는지 포함. 강사가 설명한 패턴을 동일하게 따라할 필요는 없으며 새로운 패턴을 적용해도 무방
2. 정지 조건과 예산, 컨텍스트 압축, 장기 기억(생략 가능)을 어떻게 다뤘는지 의사결정의 근거를 공개하고 설명
3. 도구 권한 등급과 승인 게이트를 정하고, 인젝션 문장으로 실제로 막히는지 확인한 결과를 설명
4. 태스크셋을 만들어 결과와 궤적으로 성능을 측정하고 그 결과를 설명
: 강사가 설명한 채점 방법을 동일하게 따라할 필요는 없으며 커스텀 지표를 추가해도 무방. 트레이스로 태스크별 비용과 지연을 함께 보고

즉
## 1. 에이전트 구조

### 1-1. 구조 선택
요구사항에 맞춰 적절한 에이전트 구조를 선택한다.

- **단일 에이전트**: 하나의 에이전트가 요청을 처리한다.
- **계획 후 실행**: 먼저 작업 계획을 세우고, 단계별로 실행한다.
- **멀티에이전트**: 여러 에이전트가 역할을 나누어 처리한다.

## 2. 하네스 설계

### 2-1. 정지 조건과 예산 설정
에이전트가 무한히 실행되거나 자원을 과도하게 사용하지 않도록 제한한다.

- 최대 반복 횟수
- 최대 토큰 수
- 최대 실행 시간
- 종료 사유 기록

### 2-2. 컨텍스트 압축
다음 단계에 필요한 정보만 남겨 컨텍스트를 관리한다.

- 유지할 정보와 제거할 정보 정의
- 요약 또는 구조화된 payload 사용
- 필수 정보가 전달되는지 확인

### 2-3. 장기기억 처리 *(선택 사항)*
장기기억을 사용할지 결정하고, 사용한다면 저장·검색·갱신 방식을 정한다.

- 어떤 정보를 기억할지
- 언제 기억을 저장하거나 갱신할지
- 기억을 검색해 활용하는 이유와 방법

## 3. 가드레일

### 3-1. 도구 권한 등급
도구별 위험도와 허용 범위를 정의한다.

- 허용 가능한 도구와 작업 범위
- 읽기·쓰기 등 권한 구분
- 입력값 검증과 접근 제한

### 3-2. 승인 게이트
중요하거나 영향이 큰 작업은 실행 전에 승인을 받도록 한다.

- 승인이 필요한 작업 정의
- 승인 전후의 처리 흐름 설계
- 승인 여부와 결과 기록

### 3-3. 인젝션 차단 실험
프롬프트 인젝션에 대한 대응을 설계하고 테스트한다.

- 공격성 입력 사례 준비
- 도구 사용이나 정책 위반 시도 점검
- 차단 여부와 실패 사례 기록

## 4. 성능 측정

### 4-1. TASK 세트 만들기
시스템의 주요 기능과 예외 상황을 포함하는 평가 태스크를 만든다.

- 대표적인 정상 요청
- 경계 조건 및 모호한 요청
- 실패·거절·복구가 필요한 상황

### 4-2. 결과 및 궤적 평가
최종 답변뿐 아니라 답을 만드는 과정도 평가한다.

- **결과 평가**: 정답 여부, 형식, 근거
- **궤적 평가**: 도구 선택, 실행 순서, 재시도, 정책 준수

### 4-3. 태스크별 비용·지연 보고
각 태스크의 실행 기록을 바탕으로 비용과 지연을 측정한다.

- 태스크별 토큰 사용량과 비용
- 실행 시간과 지연
- TRACE를 통한 단계별 도구 호출 및 실행 경로 기록

## 우선 읽을 파일 10개

순서는 프로젝트를 설계하고 구현하는 순서다. 각 링크는 원본의 전체 경로를 가리킨다.

| 순서 | 파일 | 연결되는 요구사항 | 직접 확인할 부분과 프로젝트에 쓰는 이유 |
|---|---|---|---|
| 1 | [day10/mini_project_week2.txt](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day10/mini_project_week2.txt>) | ①②③④ | 사용자가 제시한 네 요구사항과 일치하는 원문이다. 구현 전에 제출물의 범위를 확정하는 체크리스트로 쓴다. |
| 2 | [day06/1. agent_loop.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day06/1. agent_loop.ipynb>) | ①②④ | `run`, `call_tool`, `run_budgeted`, `trace`. 단일 에이전트가 모델→도구→결과→모델을 반복하는 구조, 정상 완료·반복·토큰·시간 예산의 정지 사유를 이해하는 출발점이다. |
| 3 | [day07/4. planning.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day07/4. planning.ipynb>) | ①②④ | `make_plan`, `anchor`, `execute`, `plan_execute`, `trial`, `RESULTS`. ReAct, 계획 앵커, Plan&Execute를 같은 실행 모델과 채점기로 비교한다. 계획을 도입할 이유를 정확도·비용·시간으로 설명할 때 가장 직접적인 자료다. |
| 4 | [day08/9. topologies.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day08/9. topologies.ipynb>) | ①②④ | 단일 실행과 문서별 분리 실행의 `solo_peak`, `solo_total`, `peaks`, `totals` 비교 및 협업 패턴 표. 멀티에이전트가 필요한지, 컨텍스트를 나누는 이점과 총 입력량 증가를 함께 설명한다. 여기서는 품질 향상까지 입증하지는 않는다. |
| 5 | [day08/5. harness_core.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day08/5. harness_core.ipynb>) | ①②③④ | `CONFIG`, `call_tool`, `run`, `with_config`. Runtime·ToolRegistry·Session·Trace·Policy가 어디에 있는지 보여 준다. 프로젝트의 중심 뼈대로 가장 추천한다. 반복·토큰·시간 예산, 승인 대상 도구, 오류 문구를 설정으로 분리한다. |
| 6 | [day07/3. context_engineering.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day07/3. context_engineering.ipynb>) | ②④ | `compact`, `read_offload`, `read_span`, `search`, `show`. 그대로 유지·요약 압축·파일 오프로딩·검색의 입력 토큰을 비교한다. 무엇을 보존하고 어떤 정보를 다시 읽을 수 있게 할지 설계하는 자료다. 답의 정확도 평가는 별도로 붙여야 한다. |
| 7 | [day07/3-1. context_and_cache.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day07/3-1. context_and_cache.ipynb>) | ②④ | `dollars`, `trial`, `summarize`, `compact_batch`. 캐시 입력 토큰과 일반 입력·출력을 분리하고 요약 호출 비용도 포함한다. 압축으로 토큰이 줄어도 비용이 늘 수 있는 이유를 설명하고, 태스크별 비용 계산을 보완하는 데 쓴다. |
| 8 | [day06/2. tool_design.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day06/2. tool_design.ipynb>) | ②③④ | `ReadDoc.inside_corpus`, `registry_gated`, `GATED`, `requested`, 결과 크기 제한. JSON 스키마 외에 경로·대상 자원을 검증하고, 실행 전에 쓰기 승인을 확인하는 구조를 익힌다. |
| 9 | [day10/14. guardrails.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day10/14. guardrails.ipynb>) | ③④ | `GRADE`, `GATED`, `input_gate`, `call_tool`, `EVENTS`, `PAYLOADS`, `attack`. 읽기·쓰기·외부 전송 등급, 승인 기록, 시스템 공지 위장·업무 절차 위장·사용자 사칭 공격, 무방어/데이터 표시/게이트 유지 비교가 있다. ③의 핵심 참고 파일이다. |
| 10 | [day10/15. agent_eval.ipynb](<//wsl.localhost/Ubuntu-22.04/home/ubuntu/work/kosa-ict-genai-2026-hyundai/src/exercise/suintyu/day10/15. agent_eval.ipynb>) | ④ | `TASKS`, `run`, `grade_result`, `grade_trajectory`, `evaluate`, `quadrants`, `check`. 20개 문항으로 답이 맞는지와 필요한 도구를 올바르게 썼는지를 따로 평가하고 회귀 기준선을 저장한다. 태스크별 비용은 추가해야 한다. |

구조 선택을 이미 끝냈다면 3번과 4번은 선택 근거를 확인하는 용도로 읽고, 실제 구현은 5번 하네스에 6~10번 기능을 붙이는 방식이 편하다. ①에서 세 구조를 모두 구현할 필요는 없다. 선택한 구조와 배제한 대안의 이유를 설명하면 된다.