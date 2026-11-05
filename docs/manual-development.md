# 개발 환경과 컨테이너 실행 참고

웹 앱 실행만 필요하면 [README의 Docker Compose 실행](../README.md#공통-실행--windows--macos--linux)을 사용한다. 이 문서는 코드 편집과 Vite 개발 서버를 위한 선택 경로다.

## 준비

- Python 3.11 이상, 권장 3.12. CI와 컨테이너는 3.12를 사용한다.
- Node 24.22.2와 npm.
- Semgrep 격리를 위한 Docker. 원본 Java/Maven 코드를 실행하지 않는다.

Python은 [공식 다운로드](https://www.python.org/downloads/)에서 OS에 맞게 설치한다. Windows는 Python 3.12와 Launcher를 설치한 뒤 새 PowerShell에서 `py -0p`, `py -3.12 --version`을 확인한다. macOS/Linux는 `python3.12 --version`을 확인한다. Python 3.10/3.9는 사용할 수 없다. Node는 [공식 다운로드](https://nodejs.org/en/download)에서 설치한 뒤 `node --version`, `npm --version`을 확인한다.

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
docker pull --platform=linux/amd64 semgrep/semgrep:1.183.0
cd frontend
npm ci --ignore-scripts
cd ..
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

## macOS / Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.lock.txt
.venv/bin/python -m pip install -e "./backend[dev]"
docker pull --platform=linux/amd64 semgrep/semgrep:1.183.0
cd frontend
npm ci --ignore-scripts
cd ..
.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Python 3.11을 설치했다면 첫 명령의 3.12를 3.11로 바꾼다. 가상환경은 운영체제마다 새로 만들고 Windows의 .venv를 WSL/macOS에서 공유하지 않는다.

두 번째 터미널에서 프로젝트의 `frontend` 폴더로 이동해 `npm run dev`를 실행한다. UI는 http://127.0.0.1:5173, API 문서는 http://127.0.0.1:8000/docs 이다. Compose와 직접 실행은 8000 포트가 겹치므로 한 경로만 실행한다.

수동 실행에서는 .env를 자동으로 읽지 않는다. 에이전트 분석을 실행하려면 PowerShell의 `$env:OPENAI_API_KEY` 또는 bash/zsh의 `export OPENAI_API_KEY` 등으로 환경변수를 설정한다. 계획·검토 모델과 비용 변수는 .env.example을 참고한다. 키를 명령 이력이나 저장소에 기록하지 않도록 편집기/IDE의 비공개 환경 설정을 사용한다.

## 컨테이너 실행 조건

지원 목표는 Docker로 Linux 컨테이너를 실행할 수 있는 Windows, Intel/Apple Silicon macOS, Linux PC다. Docker가 금지된 PC, 가상화 미지원 환경, Windows 컨테이너 모드, 원격 Docker daemon은 지원 대상에 포함하지 않는다.

앱 이미지는 호스트 CPU에 맞게 빌드하며 Semgrep은 `linux/amd64` 이미지로 고정한다. Apple Silicon에서는 Docker Desktop의 x86 에뮬레이션이 필요해 첫 분석이 더 느릴 수 있다. Linux ARM64에서는 별도로 amd64 에뮬레이션을 준비해야 한다. Linux의 Docker 소켓이 기본 위치와 다르면 `.env`의 `DOCKER_SOCKET_PATH`에 실제 소켓 경로를 지정한다.

## 컨테이너 권한과 격리

앱은 스캐너 컨테이너를 생성하기 위해 Docker 소켓에 접근하므로 Docker daemon 권한을 가진다. 포트는 `127.0.0.1`에만 바인딩한다. 신뢰하는 개발 저장소를 로컬에서 실행하는 구성이며 공개 서버 배포용이 아니다.

분석 대상에는 Docker 소켓을 전달하지 않는다. 이번 입력과 규칙만 별도 볼륨 하위 경로로 읽기 전용 공유한다. Semgrep은 비루트·네트워크 차단·읽기 전용 루트·CPU/메모리/PID 제한으로 실행한다. 정상/오류 종료 시 검사 입력 복사본을 정리한다.

## 프로젝트 저장

프로젝트 카탈로그, 사용자 ZIP, 검사 기록은 Python 표준 라이브러리 SQLite로 로컬 저장한다. 별도 DB 서버는 필요 없다. 수동 실행의 기본 파일은 `data/projects.sqlite3`이며 `PATCHLENS_DATA_DIR`로 디렉터리를 지정할 수 있다. 테스트는 임시 디렉터리를 사용한다.

Compose는 `project-data` 볼륨을 `/data`에 마운트한다. `docker compose down`이나 이미지 재빌드는 프로젝트 데이터를 보존한다. `docker compose down --volumes`는 검사 입력 볼륨뿐 아니라 사용자 프로젝트와 모든 검사 기록도 삭제하므로 전체 초기화를 의도할 때만 사용한다.

PatchLens의 Compose 프로젝트 이름은 `patchlens`, 기본 데이터 볼륨은 `patchlens-project-data`다. 제품 이름 변경 전의 데이터 볼륨을 계속 쓰려면 `.env`의 `PATCHLENS_PROJECT_VOLUME`에 기존 볼륨 이름을 지정할 수 있다. 기존 `VULNGUARD_DATA_DIR`와 `VULNGUARD_SCAN_VOLUME` 환경변수도 호환용으로 읽으며, 새 `PATCHLENS_` 설정이 우선한다. 고정 평가 자료의 과거 패키지 좌표·스냅샷 ID는 재현성 식별자로 보존한다.

기본 프로젝트는 시작 시 4개를 자동 등록하며 삭제 API에서도 보호한다. 업로드 ZIP은 검사·미리보기 때만 임시 디렉터리에 풀고 정리한다. 프로세스 종료로 남은 RUNNING 기록은 다음 실행에서 INTERRUPTED로 표시한다. 모델 키는 이 데이터 파일에 저장하지 않는다.

## 개발 중 문제 확인

- Docker 연결 오류는 `docker version`의 Server 응답과 Docker Desktop/Engine 실행 상태를 확인한다.
- 앱이 unhealthy이거나 분석이 실패하면 `docker compose logs app scanner-image`로 확인한다. 키가 설정된 환경에서는 `docker compose config`의 전체 출력을 공유하지 않는다.
- 이전 Windows 체크아웃에 CRLF 파일이 남아 골든셋 해시가 불일치하면 작업물을 보존하고 LF로 체크아웃된 별도 작업 폴더에서 확인한다. `.gitattributes`가 새 체크아웃의 LF를 고정한다. 기대 정답이나 해시를 실행 결과에 맞춰 바꾸지 않는다.

## 60개 태스크 평가

고정된 입력·정답으로 SAST 20개, SCA 20개, 하네스 10개, 가드레일 10개를 채점한다. SAST/SCA는 서비스와 같은 에이전트를 실행한다. 하네스/가드레일은 모의 도구·모델로 오류와 공격을 재현하는 정책 테스트다. 테스트 대역을 실제 모델 성능으로 집계하지 않는다.

### Docker Compose로 평가

앱이 실행 중인 상태에서 프로젝트 폴더의 터미널을 연다. 먼저 데이터 준비 상태만 확인한다. 이 명령은 분석을 실행하거나 실제 모델을 호출하지 않는다.

```text
docker compose exec app python -m evaluation.cli golden-validate
```

아래 명령은 60개 과제를 채점한다. SAST/SCA 40개에서는 실제 AI 호출 비용이 발생할 수 있다. 키·모델이 없으면 해당 태스크는 NOT_READY로 남긴다.

```text
docker compose exec app python -m evaluation.cli run --output /tmp/run.json
```

컨테이너의 앱 경로는 읽기 전용이므로 결과를 쓰기 가능한 `/tmp`에 저장한다. JSON은 태스크별 결과·실행 기록·사용량을 담고, 함께 생성되는 Markdown은 읽기 쉬운 요약이다. 컨테이너를 정리하기 전에 다음 명령으로 로컬에 복사한다.

```text
docker compose cp app:/tmp/run.json evaluation/results/run.json
docker compose cp app:/tmp/run.md evaluation/results/run.md
```

웹 화면의 평가 표에도 반영하려면 JSON을 로컬 `evaluation/reports/latest.json`에 복사한 뒤 앱 이미지를 다시 빌드한다. 기존 보고서를 보존해야 한다면 먼저 별도 이름으로 복사해 둔다.

```text
docker compose cp app:/tmp/run.json evaluation/reports/latest.json
docker compose up --build --force-recreate
```

### Python을 직접 설치한 환경에서 평가

앞에서 준비한 가상환경을 사용한다. 아래 `python`은 Windows에서는 `.\.venv\Scripts\python.exe`, macOS/Linux에서는 `.venv/bin/python`으로 바꿔 실행할 수 있다.

```text
python -m evaluation.cli golden-validate
python -m evaluation.cli run --output evaluation/results/run.json
python -m evaluation.cli run --task SAST-001
```

Windows에서는 `.\scripts\evaluate.ps1 golden-validate`와 `.\scripts\evaluate.ps1 run`도 사용할 수 있다. 가상환경이 활성화되어 있고 make가 설치되어 있으면 `make eval`, `make eval TASK=SAST-001`, `make eval-report`를 사용할 수 있다.

종료 코드는 0=선택한 평가 통과, 1=FAIL/ERROR 또는 구조 오류, 2=NOT_READY 포함이다. `golden-validate`의 PASS는 데이터 준비 상태만 뜻한다.

### 정답과 보고서 관리

60개 기대 정답은 실행 결과와 별개로 고정되어 있다. 검수는 Codex의 소스 대조 자체 검수이며 독립적인 사람 검수는 아니다. 정답과 위치표는 평가기만 읽고, 분석기는 입력 파일과 제한된 입력 정보만 받는다.

`evaluation/reports`의 기존 파일은 과거 실행 기록이다. 현재 단일 에이전트 보고서가 아니면 UI에서 현재 평가로 표시하지 않는다. 실행하지 못한 태스크는 통과로 표시하지 않는다. 워크플로를 별도로 실행한 경우 GitHub Actions의 JSON/Markdown/TRACE는 해당 실행의 artifact에 보관되며, 로컬 실행 결과와 구분한다.

## 개발 코드 검사

개발 코드 변경 후 구현의 동작·코드 규칙·타입·빌드를 검사한다. 실제 유료 모델의 분석 성능은 60개 태스크 평가에서 별도로 확인한다.

프로젝트 폴더에서 준비한 Python 가상환경으로 실행한다. pytest, Ruff, mypy를 차례로 확인하며 하나라도 실패하면 실패로 종료한다.

```text
python scripts/check_project.py
```

프런트엔드는 Node/npm 의존성 설치를 마친 뒤 `frontend` 폴더에서 실행한다.

```text
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```
