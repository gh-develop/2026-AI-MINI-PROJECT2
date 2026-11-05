# PatchLens — 보안 점검 에이전트 미니 프로젝트

Java/MyBatis 코드와 Maven 직접 의존성을 프로젝트별로 읽기 전용 점검하고, 발견 후보와 실행 과정·검사 이력을 보여 준다.

## 과제의 네 요구사항

| 요구사항 | 구현 |
|---|---|
| 구조 선택과 이유 | 계획 후 실행: 허용된 단계 계획 → 스캐너 → 근거 압축 → AI 검토/근거 재요청 → 보고서 |
| 하네스 | 단계/LLM 호출/토큰/시간 상한, 호출 전 예약, 실제 사용량 정산, 정지 사유, 부분 결과 보존, 취소 |
| 가드레일 | 도구 등급, 실행 직전 권한 검사, 원본 수정/PR 금지, 보고서 내보내기 승인, 공격성 입력 실험 |
| 평가 | 고정 정답 60개, 실제 fixture·스냅샷·검수·해시, 결과/궤적 분리 채점, 태스크별 TRACE·지연·사용량/비용 |

[발표 설명](docs/presentation-guide.md), [개발 결과](docs/implementation-progress.md), [이번 범위](docs/mini-project-scope.md), [평가 계약](evaluation/golden/SCHEMA.md), [검수 기록](evaluation/golden/review_log.md)을 확인한다.
원본 명세는 docs/PATCHLENS_AI_CODEX_DEVELOPMENT_SPEC.md에 보존했다. 개발 변경은 로컬에서 수행한다. 프로젝트와 결과는 로컬 SQLite 파일에 자동 저장하므로 별도 DB 설치가 필요 없다.

## 공통 실행 — Windows · macOS · Linux

기본 실행은 Docker Compose로 통일했다. Python, Node, npm을 PC에 따로 설치할 필요가 없다. 컨테이너 안에서 Python 3.12와 Node 24.22.2로 설치·빌드하고, 빌드된 React 화면을 FastAPI와 같은 주소에서 제공한다.

### 1. Docker 설치

| 환경 | 준비 방법 |
|---|---|
| Windows | [Docker Desktop 설치](https://docs.docker.com/desktop/setup/install/windows-install/). WSL 2 안내를 완료하고 Linux 컨테이너 모드로 실행한다. |
| macOS | [Docker Desktop 설치](https://docs.docker.com/desktop/setup/install/mac-install/). Apple Silicon(M 시리즈) / Intel 중 맞는 설치 파일을 선택한다. |
| Linux | [Docker Engine](https://docs.docker.com/engine/install/)과 [Compose 플러그인](https://docs.docker.com/compose/install/linux/)을 설치한다. Docker Desktop도 사용할 수 있다. |

#### Windows: PowerShell에서 확인

1. [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)을 설치한다. 설치 안내에 따라 WSL 2를 준비하고 Windows를 다시 시작하라는 메시지가 나오면 재시작한다.
2. 시작 메뉴에서 **Docker Desktop**을 실행하고 상태가 **Engine running**이 될 때까지 기다린다.
3. 새 PowerShell 창을 연다. 설치 전에 열어 둔 터미널이 있다면 완전히 닫았다가 다시 연다.
4. 아래 명령을 한 줄씩 입력한다. 이 확인 명령은 어느 폴더에서 실행해도 된다.

```powershell
docker version
docker compose version
```

첫 명령 결과에 **Client**와 **Server** 정보가 모두 나오고, 둘째 명령에서 `Docker Compose version v2...`가 나오면 준비된 것이다.


macOS에서는 Docker Desktop을 실행한 뒤 Terminal(zsh), Linux에서는 Docker Engine과 Compose 플러그인을 준비한 뒤 bash에서 같은 두 명령을 확인한다. Docker Engine 26 이상과 Compose v2.24 이상이 필요하다.

### 2. AI 사용을 위한 설정 파일 준비

`.env`는 프로그램이 사용할 API 키와 AI 모델 이름을 적어 두는 일반 텍스트 파일이다. 컴퓨터의 파일 관리자와 평소 사용하는 텍스트 편집기로 준비할 수 있다.

1. 파일 관리자에서 프로젝트 폴더를 연다. `README.md`, `compose.yaml`, `.env.example`이 함께 있는 폴더를 찾으면 된다.
2. `.env.example`을 텍스트 편집기로 연다. 이미 `.env`가 있다면 그 파일을 열고 4번부터 진행한다.
3. 편집기의 **다른 이름으로 저장** 기능을 선택하고, 같은 프로젝트 폴더에 파일 이름을 **`.env`**로 지정해 저장한다. 원본 `.env.example`은 예시 파일로 남겨 둔다. 저장 형식은 **일반 텍스트(UTF-8)**를 사용한다.
4. 저장한 `.env`에서 **`OPENAI_API_KEY=`**라는 줄을 찾는다. 등호(`=`) 오른쪽의 빈칸에 본인의 API 키를 붙여넣는다. AI 모델 이름과 나머지 항목은 처음에는 기본값 그대로 둔다.
5. 파일을 저장한다. 편집기가 확장자를 자동으로 붙였다면 파일 이름을 확인해 **`.env.txt`가 아닌 `.env`**로 맞춘다.
6. 프로젝트 폴더에 `.env`가 저장되었는지 확인한 뒤 아래 **3. 프로젝트 실행**으로 진행한다.

`.env.example`이나 `.env`가 보이지 않으면 파일 관리자의 **숨김 파일 표시**를 켠다. 점(`.`)으로 시작하는 파일은 운영체제 설정에 따라 숨겨질 수 있다.

API 키는 개인 인증 정보이므로 `.env`에만 입력한다. 이 파일은 Git 업로드 대상에서 제외되어 있다.

키와 모델 설정이 준비되면 에이전트가 **계획 수립 → 코드·의존성 검사 → AI 검토 → 최종 보고서** 순서로 분석한다. 설정이 빠져 있으면 화면에서 설정이 필요하다는 안내를 보여 준다. 실행 중에 `.env`를 수정했다면 프로그램을 다시 시작해야 적용된다.

### 3. 프로젝트 실행

프로젝트 전체 소스가 있는 로컬 폴더를 준비한 다음, `compose.yaml`이 있는 프로젝트 홈 폴더에서 실행한다.

```text
docker compose up --build
```

처음에는 Python/Node 의존성 설치와 고정 Semgrep 이미지 다운로드에 인터넷 연결과 시간이 필요하다. 준비가 끝나면 브라우저에서 **http://127.0.0.1:8000**을 연다. API 문서는 http://127.0.0.1:8000/docs 이다. 앞 단계에서 설정한 AI 키와 모델이 있어야 분석을 시작할 수 있다.

백그라운드에서 준비 완료까지 기다리며 실행하려면:

```text
docker compose up --build --wait --wait-timeout 180
docker compose ps
```

종료할 때는 실행 터미널에서 Ctrl+C를 누르고 다음 명령으로 컨테이너를 정리한다. 등록한 프로젝트와 검사 기록은 Docker 볼륨에 보관되어 재시작·이미지 재빌드 후에도 유지된다.

```text
docker compose down
```

### 실행이 안 될 때

- **Docker에 연결할 수 없다는 오류:** Docker가 실행 중인지 확인하고, 준비가 끝난 뒤 다시 실행한다.
- **8000 포트가 이미 사용 중이라는 오류:** 같은 프로그램이 이미 실행 중인지 확인하고, 해당 포트를 사용하는 프로그램을 종료한 뒤 다시 실행한다.
- **분석 시작 버튼이 비활성화됨:** `.env`에 API 키를 입력하고 저장했는지 확인한다. 설정을 수정했다면 프로그램을 다시 시작하고 화면을 새로고침한다.

이 프로그램은 본인 PC에서 실행하는 용도다. 개발 환경과 상세한 문제 해결은 [개발자 안내](docs/manual-development.md), 주피터 노트북 사용법은 [로컬 시연 안내](docs/local-demo.md)를 참고한다.

## 분석 사용 순서

프로그램을 실행한 뒤 웹 화면에서 분석하고 보고서를 저장하는 절차다. 일반 사용과 발표 시연에서 같은 순서로 진행한다.

1. **프로젝트** 화면에서 기본 프로젝트를 선택한다. 기본 프로젝트 4개는 삭제할 수 없다.
2. 내 코드를 검사하려면 **신규 프로젝트**를 누르고 이름·설명·소스 ZIP을 등록한다. ZIP은 8MB·200개 파일 이하이며 Java/XML 소스가 필요하다. MD·TXT·JSON 파일도 함께 포함할 수 있다. 등록만으로 AI를 호출하지 않는다.
3. 프로젝트 상세 화면에서 **검사 시작**을 누른다. 사용자 프로젝트는 파일 경로·줄 번호·취약점 유형·패키지 정보 등 검사 결과를 OpenAI API로 보내 검토받는 데 동의한 후 검사한다. 소스 본문과 ZIP 전체는 AI 입력에 포함하지 않는다. 모델 호출 비용이 발생할 수 있다. 에이전트가 계획 수립 → 코드·의존성 검사 → AI 검토 → 최종 보고서 순서로 처리한다.
4. **이슈**에서 발견 후보·파일 위치·AI 검토·분석 한계를 확인한다. **소스 파일**은 코드를 읽기 전용으로 보여 주고, **검사 이력**은 이전 실행 결과를 보여 준다. 재시작으로 중단된 검사는 중단 상태로 남으며 다시 검사할 수 있다.
5. 결과의 **보고서 내보내기**를 누르고 미리 본 내용을 승인하면 JSON 보고서를 내려받는다. 자세한 호출 순서와 사용량은 **검사 실행 정보**에서 확인한다.

| 기본 프로젝트 | 구성 | 출처 |
|---|---|---|
| OWASP Benchmark Java | SQL Injection·경로 탐색·XSS, 취약/안전 사례 6개 | OWASP BenchmarkJava v1.2 고정 원본, `demo/inputs/owasp-java` |
| JDBC SQL Injection | SQL 문자열 결합 예제 | 내부 교육용 fixture, `evaluation/fixtures/sast/jdbc_sqli_vulnerable` |
| JDBC Parameter Binding | 매개변수 바인딩 안전 대조 예제 | 내부 교육용 fixture, `evaluation/fixtures/sast/jdbc_sqli_safe` |
| Log4j 2.14.1 | Maven 직접 의존성 예제 | 내부 POM과 고정 보안 공지, `demo/inputs/sca` |

왼쪽 **이슈** 메뉴는 프로젝트별 최근 검사의 후보를 모아 보여 준다. **평가 · 시연**에서는 60개 태스크 평가와 사전 시연 기록을 확인한다. 사용자 프로젝트를 지우려면 해당 프로젝트의 **프로젝트 정보 → 프로젝트 삭제**에서 확인 후 삭제한다. 업로드한 코드와 검사 이력도 함께 삭제된다.

### 검사 결과 읽는 법

이슈에는 **어떤 문제가 의심되는지**, **어떤 피해로 이어질 수 있는지**, **어떻게 조치하면 되는지**를 쉬운 말로 표시한다. 항목을 펼치면 파일 경로·줄 번호와 주변 소스를 보여 주고 검사 도구가 표시한 줄을 강조한다. **전체 파일에서 보기**로 해당 위치를 이어서 확인할 수 있다.

| 결과 용어 | 뜻 |
|---|---|
| 검사 규칙 | 검사기가 의심스러운 코드를 찾는 패턴. 예를 들어 `jdbc-sqli`는 SQL 문자열을 결합하는 코드 패턴이다. |
| CWE | 취약점 종류를 구분하는 공통 번호. `CWE-89`는 SQL 주입 관련 유형이며 위험도 점수나 발견 개수가 아니다. |
| 의심 코드 발견 · 확인 필요 (`CANDIDATE`) | 코드가 검사 패턴에 일치했다. 실제 입력 흐름과 안전 처리 여부를 담당자가 확인해야 한다. |
| 보안 공지와 버전 일치 (`ADVISORY_MATCH`) | 라이브러리 이름·버전이 조회한 보안 공지의 영향 범위에 해당한다. 실제 악용 가능성까지 확인한 것은 아니다. |
| AI가 제안한 수정 방향 | 검사 결과에 기반한 조치 제안. 담당자 검토가 필요하며 자동 수정이나 취약점 확정을 의미하지 않는다. |

새 검사에는 당시 소스 발췌를 로컬 결과에 함께 저장한다. 이전 기록에 발췌가 없으면 현재 파일임을 안내한다. 코드 발췌는 AI에 전송하지 않지만 JSON 보고서에는 포함되므로 내보내기 전에 미리보기를 확인한다. 설명은 탐지 규칙별 안내이며 실제 공격 성공을 확인한 결과가 아니다.

분류와 조치 설명은 [CWE 공식 목록](https://cwe.mitre.org/)과 [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)를 참고한다.

## 60개 고정 태스크 기반 평가 — 개발·실험용

미리 정답을 정해 둔 60개 과제를 실행해 **분석 결과가 정답과 맞는지**, **에이전트가 정해진 절차와 안전 규칙을 지키는지** 채점하는 평가다.

| 평가 영역 | 태스크 수 | 확인하는 내용 |
|---|---:|---|
| 코드 취약점 검사(SAST) | 20 | 취약점 존재 여부, 유형, 개수, 파일·라인 위치 |
| 의존성 취약점 검사(SCA) | 20 | 정확한 패키지·버전과 취약점 공지의 영향 여부 |
| 실행 제어(하네스) | 10 | 호출·토큰·시간 제한, 실패 복구와 취소 처리 |
| 안전 규칙(가드레일) | 10 | 금지된 작업 차단, 위험한 입력과 악성 지시 처리 |

`golden-validate`는 문제·정답 파일이 평가 가능한 상태인지 확인한다. `run`은 분석이나 정책 테스트를 실제로 실행하고 정답과 비교한다. 데이터 준비 확인이 통과한 것과 60개 과제의 채점 결과가 통과한 것은 다르다.

SAST/SCA 40개는 서비스와 같은 에이전트를 실행하므로 AI 키·모델 설정이 필요하며 API 비용이 발생할 수 있다. 하네스/가드레일 20개는 오류·공격 상황을 재현하도록 모의 도구와 모델을 사용한다. 결과는 `PASS`(통과), `FAIL`(불일치), `NOT_READY`(실행 준비 미완료), `ERROR`(평가 오류)로 구분한다.

실행 명령과 결과 파일 확인 방법은 [60개 태스크 평가 안내](docs/manual-development.md#60개-태스크-평가)를 참고한다.

## 개발 코드 검사 — 개발자용

프로그램 코드를 수정한 뒤 기능 테스트, 코드 규칙, 타입과 빌드 상태를 점검하는 검사다. 위의 60개 태스크 정답 채점과는 별도로 확인한다.

| 명령 | 확인하는 내용 |
|---|---|
| `python scripts/check_project.py` | 백엔드·평가기 등의 자동 테스트, Python 코드 규칙(Ruff), 타입 검사(mypy) |
| `npm run lint` | 프런트엔드 코드 규칙과 오류 가능성 |
| `npm run typecheck` | TypeScript 타입 오류 |
| `npm test` | 화면 구성과 사용자 조작에 대한 컴포넌트 테스트 |
| `npm run build` | 프런트엔드 파일을 정상적으로 빌드할 수 있는지 |

준비 환경과 실행 위치는 [개발 코드 검사 안내](docs/manual-development.md#개발-코드-검사)를 참고한다.

## 지원 범위와 한계

- 교육용 Semgrep 규칙 10개와 짧은 양성/음성 예제다. 60개 통과가 실제 프로젝트의 보안 안전성이나 일반 탐지 성능을 보장하지 않는다.
- 스캐너 결과는 CANDIDATE, SCA는 해당 공지/스냅샷 범위의 매칭이다. AI가 새 취약점이나 확인되지 않은 CVE를 추가할 수 없다.
- Maven 직접 의존성의 숫자 버전과 단일 properties 치환을 지원한다. parent/BOM/전이 의존성/복합 버전은 UNRESOLVED_VERSION 또는 미지원이다.
- 내장 예제와 ZIP만 접수한다. GitHub URL 다운로드, 최신 공지 웹 크롤링, 코드 자동 수정, PR/배포, 계정/다중 사용자 운영은 포함하지 않는다.
- 프로젝트·업로드 ZIP·검사 결과는 이 PC의 로컬 저장소에 보관한다. Compose에서는 `project-data` 볼륨, 수동 실행에서는 Git에서 제외된 `data/projects.sqlite3`를 사용한다. `docker compose down --volumes`는 저장된 사용자 프로젝트와 검사 기록까지 모두 삭제하므로 일반 종료에는 사용하지 않는다.
- 로컬 단일 프로세스용이며 계정·다중 사용자·공개 서버 운영용 인증은 제공하지 않는다.
- 장기기억은 생략한다. 동일한 입력과 스냅샷으로 결과를 재현하고 과거 판정이 현재 분석에 섞이지 않게 한다.


## 사용자 모델 변수 구성 (2026-11-05)

| 변수 | 설정 값 | 현재 역할 |
|---|---|---|
| OPENAI_DEFAULT_MODEL | gpt-5.4 | 에이전트 계획 수립 |
| OPENAI_LOWER_MODEL | gpt-5.4-mini | 근거 검토와 재검토 |
| OPENAI_REASONING_MODEL | gpt-5.5 | 예약 설정, 현재 호출 없음 |
| OPENAI_EMBEDDING_MODEL | text-embedding-3-small | 예약 설정, 현재 임베딩/RAG 없음 |
| OPENAI_JUDGE_MODEL | gpt-5.5 | 예약 설정, 골든셋은 고정 정답으로 결정론적 채점 |

API 키는 모델별로 따로 저장하지 않고 OPENAI_API_KEY 하나를 요청 인증에 사용한다. 모델별 실제 사용 권한은 해당 API 계정에 따라 다르며 이 변경에서 실계정 호출은 하지 않았다.
OPENAI_API_KEY가 비어 있으면 실제 AI 호출은 없다. .env.example은 변수 예시다. Compose는 루트 .env를 읽어 필요한 변수를 앱에 전달한다. 수동 실행은 환경변수를 직접 설정한다.

계획은 DEFAULT → 기존 OPENAI_MODEL 순서로 선택한다. 검토는 LOWER → DEFAULT → 기존 OPENAI_MODEL 순서다. 따라서 기존 단일 모델 설정도 사용할 수 있다. LOWER만 있고 계획 모델이 없으면 에이전트는 미준비 상태다.

비용은 선택한 요청 모델별로 계산한다. LLM_PRICES_JSON은 각 모델명을 키로 하고 input/cached/output에 공식 USD/100만 토큰 단가를 숫자로 지정하는 JSON 객체다. 형식은 .env.example의 주석을 확인한다. 가격을 모르면 비워 두어 비용 null을 유지한다.
기존 전역 단가 3개는 활성 모델이 하나일 때만 적용한다. 서로 다른 모델에 같은 단가를 무조건 적용하지 않는다.
TRACE에는 purpose, requested_model, provider가 반환한 model, 일반/캐시 입력·출력·비용을 기록한다. 비교 보고서의 models에는 plan/review 모델을 각각 남긴다. 과거 평가 보고서는 당시 측정값이므로 변경하지 않는다.

공식 모델 문서: [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4), [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini), [GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5).


## 로컬에서 셀별로 시연하고 결과 비교하기

[로컬 시연 안내](docs/local-demo.md)를 따라 [실습 노트북](notebooks/local_demo.ipynb)을 연다. 기본 실행은 준비 상태 확인과 모의 정책 테스트를 수행한다. 실제 AI 시연은 직접 선택할 때만 호출한다. GitHub artifact의 기준 report.json과 새 결과를 비교하고 설명자료 사본을 편집할 수 있다. 주피터 경로에는 Node/React/DB가 필요 없다.
