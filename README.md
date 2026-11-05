# VulnGuard AI — 보안 점검 에이전트 미니 프로젝트

DB 없이 Java/MyBatis 코드와 Maven 직접 의존성을 읽기 전용으로 점검하고, 실행 과정과 평가 결과를 보여 준다.

## 과제의 네 요구사항

| 요구사항 | 구현 |
|---|---|
| 구조 선택과 이유 | 계획 후 실행: 허용된 단계 계획 → 스캐너 → 근거 압축 → AI 검토/근거 재요청 → 보고서 |
| 하네스 | 단계/LLM 호출/토큰/시간 상한, 호출 전 예약, 실제 사용량 정산, 정지 사유, 부분 결과 보존, 취소 |
| 가드레일 | 도구 등급, 실행 직전 권한 검사, 원본 수정/PR 금지, 보고서 내보내기 승인, 공격성 입력 실험 |
| 평가 | 고정 정답 60개, 실제 fixture·스냅샷·검수·해시, 결과/궤적 분리 채점, 태스크별 TRACE·지연·사용량/비용 |

[발표 설명](docs/presentation-guide.md), [개발 결과](docs/implementation-progress.md), [이번 범위](docs/mini-project-scope.md), [평가 계약](evaluation/golden/SCHEMA.md), [검수 기록](evaluation/golden/review_log.md)을 확인한다.
원본 명세는 docs/VULNGUARD_AI_CODEX_DEVELOPMENT_SPEC.md에 보존했다. 원격 작업과 DB 제외는 최신 사용자 요청을 따른다.

## 공통 실행 — Windows · macOS · Linux

기본 실행은 Docker Compose로 통일했다. Python, Node, npm을 PC에 따로 설치할 필요가 없다. 컨테이너 안에서 Python 3.12와 Node 24.22.2로 설치·빌드하고, 빌드된 React 화면을 FastAPI와 같은 주소에서 제공한다.

### 1. Docker 설치

| 환경 | 준비 방법 |
|---|---|
| Windows | [Docker Desktop 설치](https://docs.docker.com/desktop/setup/install/windows-install/). WSL 2 안내를 완료하고 Linux 컨테이너 모드로 실행한다. |
| MacBook / macOS | [Docker Desktop 설치](https://docs.docker.com/desktop/setup/install/mac-install/). Apple Silicon(M 시리즈) / Intel 중 맞는 설치 파일을 선택한다. |
| Linux | [Docker Engine](https://docs.docker.com/engine/install/)과 [Compose 플러그인](https://docs.docker.com/compose/install/linux/)을 설치한다. Docker Desktop도 사용할 수 있다. |

#### Windows: PowerShell에서 확인

1. [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)을 설치한다. 설치 안내에 따라 WSL 2를 준비하고 Windows를 다시 시작하라는 메시지가 나오면 재시작한다.
2. 시작 메뉴에서 **Docker Desktop**을 실행하고 상태가 **Engine running**이 될 때까지 기다린다.
3. PowerShell을 연다. IntelliJ 안에 있다면 **View → Tool Windows → Terminal**을 열어도 된다. 현재 프로젝트 폴더에 있는 IntelliJ 터미널을 그대로 써도 된다.
4. 아래 명령을 한 줄씩 입력한다. 이 확인 명령은 어느 폴더에서 실행해도 된다.

```powershell
docker version
docker compose version
```

첫 명령 결과에 **Client**와 **Server** 정보가 모두 나오고, 둘째 명령에서 `Docker Compose version v2...`가 나오면 준비된 것이다.

- `docker: 이름을 ... 찾을 수 없습니다` 또는 `docker is not recognized`: Docker Desktop이 설치되지 않았거나 설치 후 터미널을 다시 열지 않은 경우다. 설치를 마치고 PowerShell/IntelliJ를 완전히 닫았다 다시 연다.
- **일반 PowerShell에서는 되지만 IntelliJ 터미널에서만 `docker`를 찾지 못함**: IntelliJ가 Docker 설치 전의 오래된 `PATH` 환경을 물려받았을 가능성이 높다. 열려 있는 모든 IntelliJ 창을 닫고 IntelliJ를 완전히 종료한 다음 다시 시작한다. Terminal 탭만 닫았다 여는 것으로는 IDE가 물려받은 환경이 갱신되지 않는다. IntelliJ를 다시 열어 `View → Tool Windows → Terminal`에서 새 터미널을 만들고 확인한다.
  1. 일반 PowerShell에서 `(Get-Command docker).Source`를 실행해 Docker CLI가 실제로 있는지 확인한다.
  2. IntelliJ에서 `Settings → Tools → Terminal`을 열고 **Shell path**가 `powershell.exe` 또는 설치된 경우 `pwsh.exe`인지 확인한다. 적용한 뒤 기존 Terminal 탭을 닫고 새로 연다. [IntelliJ Terminal 설정](https://www.jetbrains.com/help/idea/settings-tools-terminal.html)
  3. 새 터미널에서도 안 되면 IntelliJ를 시작 메뉴에서 다시 열고, 일반 PowerShell과 IntelliJ 터미널 각각에서 `$env:Path -split ';' | Select-String 'Docker'`를 비교한다. 일반 PowerShell의 `Get-Command docker`는 성공하지만 IntelliJ의 PATH에 Docker CLI 폴더가 없으면 Windows 사용자 `Path`에 그 폴더가 등록되어 있는지 확인한 뒤 IDE를 다시 시작한다.
- `Cannot connect to the Docker daemon` 또는 Server 연결 오류: Docker Desktop을 실행하고 **Engine running** 상태를 기다린다.
- `docker compose`를 찾을 수 없음: Docker Desktop 설치를 완료한 뒤 다시 열고 `docker compose version`을 확인한다.

macOS에서는 Docker Desktop을 실행한 뒤 Terminal(zsh), Linux에서는 Docker Engine과 Compose 플러그인을 준비한 뒤 bash에서 같은 두 명령을 확인한다. Docker Engine 26 이상과 Compose v2.24 이상이 필요하다.

### 2. 프로젝트 실행

Git으로 저장소를 내려받거나 GitHub의 Download ZIP으로 내려받아 압축을 푼 다음, `compose.yaml`이 있는 프로젝트 폴더에서 실행한다. 기존 작업 폴더를 사용한다면 변경 사항을 보존한 뒤 원격 최신 내용을 반영한다.

```text
docker compose up --build
```

처음에는 Python/Node 의존성 설치와 고정 Semgrep 이미지 다운로드에 인터넷 연결과 시간이 필요하다. 준비가 끝나면 브라우저에서 **http://127.0.0.1:8000**을 연다. API 문서는 http://127.0.0.1:8000/docs 이다. A 모드는 API 키 없이 사용할 수 있다.

백그라운드에서 준비 완료까지 기다리며 실행하려면:

```text
docker compose up --build --wait --wait-timeout 180
docker compose ps
```

종료할 때는 실행 터미널에서 Ctrl+C를 누르고 다음 명령으로 컨테이너와 임시 분석 볼륨을 정리한다. 분석 기록은 메모리 기반이므로 재시작하면 사라진다.

```text
docker compose down --volumes
```

### 3. 선택: 실제 AI 사용

A 모드에는 설정이 필요 없다. B/C 모드를 사용하려면 프로젝트 루트에 `.env` 파일을 만들고 `.env.example`의 변수명을 참고해 키와 모델을 설정한 뒤 앱을 다시 생성한다. `.env`는 Git과 Docker 빌드 컨텍스트에서 제외된다. Compose가 `.env`를 읽어 필요한 변수만 앱에 전달한다. 키를 README·소스·입력창에 넣지 않는다.

```text
docker compose up --build --force-recreate --wait --wait-timeout 180
```

### 실행 조건과 문제 해결

- 지원 목표는 Docker로 Linux 컨테이너를 실행할 수 있는 Windows, Intel/Apple Silicon macOS, Linux PC다. Docker가 금지된 PC, 가상화 미지원 환경, Windows 컨테이너 모드, 원격 Docker daemon은 이 경로의 지원 대상에 포함하지 않는다.
- 앱 이미지는 호스트 CPU에 맞게 빌드한다. Semgrep은 같은 `linux/amd64` 이미지로 고정했다. Apple Silicon에서는 Docker Desktop의 x86 에뮬레이션이 필요하며 첫 분석이 더 느릴 수 있다. Linux ARM64에서는 별도로 amd64 에뮬레이션을 준비해야 한다.
- `Cannot connect to the Docker daemon`: Docker Desktop/Engine 실행 상태와 `docker version`의 Server 응답을 확인한다.
- `port is already allocated`: 8000 포트를 사용하는 기존 프로그램을 종료한 뒤 다시 실행한다.
- 앱이 unhealthy이거나 분석이 실패하면 `docker compose logs app scanner-image`로 확인한다. 키가 설정된 환경에서는 `docker compose config`의 전체 출력을 공유하지 않는다.
- 이 구성은 신뢰하는 개발 저장소를 로컬에서 실행하기 위한 것이다. 앱이 스캐너 컨테이너를 생성하기 위해 Docker 소켓에 접근하므로 Docker daemon 권한을 가진다. 포트는 `127.0.0.1`에만 바인딩하며 공개 서버 배포용으로 사용하지 않는다.
- 분석 대상에는 Docker 소켓을 전달하지 않는다. 이번 입력과 규칙만 별도 볼륨 하위 경로로 읽기 전용 공유하고, Semgrep의 비루트·네트워크 차단·읽기 전용 루트·CPU/메모리/PID 제한을 유지한다. 정상/오류 종료 시 입력 복사본을 정리한다. 강제 전원 종료 후 남은 입력은 `docker compose down --volumes`로 삭제한다.
- 이전 Windows 체크아웃에 CRLF 파일이 남아 골든셋 해시가 불일치하면, 작업물을 보존하고 새 폴더에 다시 clone한다. `.gitattributes`가 새 체크아웃의 LF를 고정한다. 기대 정답이나 해시를 실행 결과에 맞춰 바꾸지 않는다.
- Linux에서 Docker 소켓이 기본 위치와 다르면 `.env`의 `DOCKER_SOCKET_PATH`로 실제 소켓 경로를 지정할 수 있다.

직접 Python/Node를 설치해 개발하거나 주피터 노트북을 실행하는 방법은 [수동 개발 환경](docs/manual-development.md)과 [로컬 시연 안내](docs/local-demo.md)를 참고한다.

## 화면에서 확인할 순서

1. JDBC 예제와 A를 선택하고 분석 시작.
2. 발견 후보의 파일/라인/룰/근거와 TRACE 확인.
3. 보고서 내보내기 요청 → 내용 미리보기 → 승인 또는 거절.
4. 고정 정답 60개 평가 표에서 결과/궤적/지연 확인.
5. AI를 설정했다면 C로 실행해 계획과 검토 호출/사용량 확인.
6. ZIP 입력은 8MB/200개 파일 이하 Java/XML/MD/TXT/JSON만 허용한다. 비공개 프로젝트의 외부 AI 전송은 별도 동의가 필요하다.

## 실제 평가

Compose 앱에서 공통 명령으로 실행하려면:

```text
docker compose exec app python -m evaluation.cli golden-validate
docker compose exec app python -m evaluation.cli run --mode A --output /tmp/run.json
```

아래 명령은 수동 개발 환경용이다.

```powershell
.\scripts\evaluate.ps1 golden-validate
.\scripts\evaluate.ps1 run -Mode A
.\scripts\evaluate.ps1 compare
```

공통 CLI:

```bash
python -m evaluation.cli golden-validate
python -m evaluation.cli run --mode A --output evaluation/results/run.json
python -m evaluation.cli run --mode C --task SAST-001
python -m evaluation.cli compare --output evaluation/results/compare.json
```

make가 있으면 make eval MODE=A / make eval TASK=SAST-001 / make eval-compare / make eval-report를 사용한다.
종료 코드 0=선택된 모든 평가 통과, 1=FAIL/ERROR 또는 구조 오류, 2=NOT_READY 포함.
golden-validate의 PASS는 데이터 준비 상태만 의미한다.

60개 expected는 실행 결과를 보기 전에 유지한 채 fixture를 구현했다. Codex의 소스 대조 자체 검수이며 독립적인 사람 검수는 아니다. 정답 파일은 평가기만 읽고, 분석기는 입력 DTO/fixture만 받는다. Semgrep 컨테이너에는 source와 rule만 읽기 전용으로 마운트한다.

A는 실제 스캐너·고정 스냅샷 평가다. 하네스/가드레일은 의도적으로 fake clock/tool/model을 주입한 fault·정책 테스트다. 이를 실제 LLM 품질 실험으로 표시하지 않는다.
B/C의 실제 모델 호출은 키가 없으면 해당 40개 탐지 태스크를 NOT_READY로 남긴다. 단가는 임의로 고정하지 않는다. 일반 입력·캐시 입력·출력을 각각 계산하고 단가 미설정/실패 응답의 비용은 null이다. cost_usd는 LLM 비용이며 CI/CPU/도구 비용은 포함하지 않는다.

Actions에서 JSON/Markdown/TRACE를 artifact로 보관한다. 저장소 evaluation/reports의 보고서는 source_commit이 가리키는 실제 실행 결과다.

## 검증 명령

```bash
python scripts/check_project.py
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

## 지원 범위와 한계

- 교육용 Semgrep 규칙 10개와 짧은 양성/음성 예제다. 60개 통과가 실제 프로젝트의 보안 안전성이나 일반 탐지 성능을 보장하지 않는다.
- 스캐너 결과는 CANDIDATE, SCA는 해당 공지/스냅샷 범위의 매칭이다. AI가 새 취약점이나 확인되지 않은 CVE를 추가할 수 없다.
- Maven 직접 의존성의 숫자 버전과 단일 properties 치환을 지원한다. parent/BOM/전이 의존성/복합 버전은 UNRESOLVED_VERSION 또는 미지원이다.
- 내장 예제와 ZIP만 접수한다. GitHub URL 다운로드, 최신 공지 웹 크롤링, 코드 자동 수정, PR/배포, 계정/다중 사용자 운영은 포함하지 않는다.
- 단일 프로세스 메모리에 최대 20개 결과를 보관하며 재시작하면 사라진다. 공개 서버 운영용 인증 서비스가 아니다.
- 장기기억은 생략한다. 동일한 입력과 스냅샷으로 결과를 재현하고 과거 판정이 현재 분석에 섞이지 않게 한다.


## 원격에서 실제 B/C 모델 평가

GitHub 저장소 Settings에서 Secret OPENAI_API_KEY를 설정한다. 모델 Variables는 OPENAI_DEFAULT_MODEL=gpt-5.4, OPENAI_LOWER_MODEL=gpt-5.4-mini를 사용하며 미설정 시 workflow가 이 값을 기본으로 전달한다. 비용 계산에는 모델별 LLM_PRICES_JSON을 선택적으로 설정한다. 키는 코드나 채팅으로 전달하지 않는다.
Actions → Mini project checks → Run workflow → run_llm=true를 명시적으로 선택할 때만 실제 유료 호출을 허용한다. 자동 push/PR 검증에는 키를 전달하지 않는다.
B/C 합계 최대 160회 모델 호출, 각 탐지 태스크당 30,000토큰/120초 상한이다. 모델/가격에 따라 비용이 달라진다. 실제 모델 비교는 1회 실행이며 반복 실험은 별도다.


## 사용자 모델 변수 구성 (2026-11-05)

| 변수 | 설정 값 | 현재 역할 |
|---|---|---|
| OPENAI_DEFAULT_MODEL | gpt-5.4 | C의 계획 수립 |
| OPENAI_LOWER_MODEL | gpt-5.4-mini | B/C의 근거 검토와 재검토 |
| OPENAI_REASONING_MODEL | gpt-5.5 | 예약 설정, 현재 호출 없음 |
| OPENAI_EMBEDDING_MODEL | text-embedding-3-small | 예약 설정, 현재 임베딩/RAG 없음 |
| OPENAI_JUDGE_MODEL | gpt-5.5 | 예약 설정, 골든셋은 고정 정답으로 결정론적 채점 |

API 키는 모델별로 따로 저장하지 않고 OPENAI_API_KEY 하나를 요청 인증에 사용한다. 모델별 실제 사용 권한은 해당 API 계정에 따라 다르며 이 변경에서 실계정 호출은 하지 않았다.
OPENAI_API_KEY가 비어 있으면 실제 AI 호출은 없다. .env.example은 변수 예시다. Compose는 루트 .env를 읽어 필요한 변수를 앱에 전달한다. 수동 실행은 환경변수를 직접 설정한다.

계획은 DEFAULT → 기존 OPENAI_MODEL 순서로 선택한다. 검토는 LOWER → DEFAULT → 기존 OPENAI_MODEL 순서다. 따라서 기존 단일 모델 설정도 사용할 수 있다. LOWER만 있으면 B는 준비되지만, 계획 모델 없는 C는 미준비다.

비용은 선택한 요청 모델별로 계산한다. LLM_PRICES_JSON은 각 모델명을 키로 하고 input/cached/output에 공식 USD/100만 토큰 단가를 숫자로 지정하는 JSON 객체다. 형식은 .env.example의 주석을 확인한다. 가격을 모르면 비워 두어 비용 null을 유지한다.
기존 전역 단가 3개는 활성 모델이 하나일 때만 적용한다. 서로 다른 모델에 같은 단가를 무조건 적용하지 않는다.
TRACE에는 purpose, requested_model, provider가 반환한 model, 일반/캐시 입력·출력·비용을 기록한다. 비교 보고서의 models에는 plan/review 모델을 각각 남긴다. 과거 평가 보고서는 당시 측정값이므로 변경하지 않는다.

공식 모델 문서: [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4), [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini), [GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5).


## 로컬에서 셀별로 시연하고 결과 비교하기

[로컬 시연 안내](docs/local-demo.md)를 따라 [실습 노트북](notebooks/local_demo.ipynb)을 연다. 기본 실행은 키 없이 공개 소스/정책 테스트를 수행한다. 실제 AI 시연은 직접 선택할 때만 호출한다. GitHub artifact의 기준 report.json과 새 결과를 비교하고 설명자료 사본을 편집할 수 있다. 주피터 경로에는 Node/React/DB가 필요 없다.
