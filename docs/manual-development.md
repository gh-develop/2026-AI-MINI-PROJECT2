# 개발 환경과 컨테이너 실행 참고

웹 앱 실행만 필요하면 [README의 Docker Compose 실행](../README.md#공통-실행--windows--macos--linux)을 사용한다. 이 문서는 코드 편집과 Vite 개발 서버를 위한 선택 경로다.

## 준비

- Python 3.11 이상, 권장 3.12. CI와 컨테이너는 3.12를 사용한다.
- Node 24.22.2와 npm.
- Semgrep·OSV-Scanner 격리를 위한 Docker. 분석 대상 코드·빌드·플러그인을 실행하지 않는다.

Python은 [공식 다운로드](https://www.python.org/downloads/)에서 OS에 맞게 설치한다. Windows는 Python 3.12와 Launcher를 설치한 뒤 새 PowerShell에서 `py -0p`, `py -3.12 --version`을 확인한다. macOS/Linux는 `python3.12 --version`을 확인한다. Python 3.10/3.9는 사용할 수 없다. Node는 [공식 다운로드](https://nodejs.org/en/download)에서 설치한 뒤 `node --version`, `npm --version`을 확인한다.

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
docker pull --platform=linux/amd64 semgrep/semgrep:1.183.0
docker pull --platform=linux/amd64 ghcr.io/google/osv-scanner:v2.7.1
.\.venv\Scripts\python.exe -m app.scanner_assets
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
docker pull --platform=linux/amd64 ghcr.io/google/osv-scanner:v2.7.1
.venv/bin/python -m app.scanner_assets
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

앱 이미지는 호스트 CPU에 맞게 빌드하며 두 스캐너는 `linux/amd64` 이미지로 고정한다. Apple Silicon에서는 Docker Desktop의 x86 에뮬레이션이 필요해 첫 분석이 더 느릴 수 있다. Linux ARM64에서는 별도로 amd64 에뮬레이션을 준비해야 한다. Linux의 Docker 소켓이 기본 위치와 다르면 `.env`의 `DOCKER_SOCKET_PATH`에 실제 소켓 경로를 지정한다.

## 컨테이너 권한과 격리

앱은 스캐너 컨테이너를 생성하기 위해 Docker 소켓에 접근하므로 Docker daemon 권한을 가진다. 포트는 `127.0.0.1`에만 바인딩한다. 신뢰하는 개발 저장소를 로컬에서 실행하는 구성이며 공개 서버 배포용이 아니다.

분석 대상에는 Docker 소켓을 전달하지 않는다. 이번 입력·설정·규칙/공지 DB만 별도 볼륨 하위 경로로 읽기 전용 공유한다. Semgrep과 OSV-Scanner는 비루트·네트워크 차단·읽기 전용 루트·CPU/메모리/PID 제한으로 실행한다. 정상/오류 종료 시 검사 입력 복사본을 정리한다. OSV는 오프라인·의존성 외부 해석 없음·호출 분석 비활성화로 실행하며 대상 설정의 검사 제외·패키지 버전 덮어쓰기를 사용하지 않는다.

## 검사 규칙과 공지 DB 준비

Compose는 `scanner-assets` 준비 서비스가 고정 도구로 공개 규칙을 검증한 뒤 앱을 시작한다. 규칙과 공지 DB는 `patchlens-scanner-assets` 볼륨에 보관한다. Python 직접 실행은 Git에서 제외한 `.scanner-assets` 폴더를 사용하며 `PATCHLENS_SCANNER_ASSETS_DIR`로 바꿀 수 있다. 캐시에는 공개 규칙·공지 DB와 메타데이터만 저장하고 대상 코드는 보관하지 않는다.

앞에서 설치한 가상환경의 Python을 사용한다. 아래 `python`은 Windows에서는 `.\.venv\Scripts\python.exe`, macOS/Linux에서는 `.venv/bin/python`으로 바꾼다.

```text
python -m app.scanner_assets
python -m app.scanner_assets --ecosystem Maven --ecosystem npm --ecosystem PyPI
python -m app.scanner_assets --update
```

첫 명령은 공개 기본·추가 규칙을 내려받아 고정 Semgrep과 호환성을 확인한다. 둘째 명령은 지정 생태계의 OSV DB도 미리 준비한다. 마지막 명령은 규칙과 이미 준비한 생태계의 DB를 명시적으로 갱신한다. 일반 준비는 24시간 이내 규칙을 재사용하며 오래된 규칙은 재검증한다. 검사에서 처음 발견한 생태계의 DB는 앱이 자동 준비하지만, 큰 DB는 첫 검사 시간 예산을 소모하므로 필요한 생태계를 미리 준비할 수 있다. DB 다운로드는 생태계당 256MiB, 개별 요청은 최대 60초이며 전체 작업 예산도 적용한다.

Compose에서 같은 작업은 다음처럼 실행한다. 이미지가 이미 준비된 실행 환경을 전제로 한다.

```text
docker compose run --rm --no-deps scanner-assets python -m app.scanner_assets --update
docker compose run --rm --no-deps scanner-assets python -m app.scanner_assets --ecosystem Maven --ecosystem npm --ecosystem PyPI
```

규칙은 다운로드·호환성 검사에 성공한 새 스냅샷만 활성화한다. 개별 검사 중에는 스냅샷을 바꾸지 않는다. OSV DB는 공식 사본의 SHA-256·다운로드 시점을 기록하며 각 파일을 검증한 뒤 사용한다. 갱신 실패 시 기존 파일을 덮어쓰지 않는다. 검사 중 DB 준비 실패는 `PARTIAL`로 남고 기존 결과·패키지 목록을 보존한다. 필수 규칙 준비 실패는 시작 오류이므로 `scanner-assets` 로그를 확인한다. 준비/갱신 명령은 대상 코드와 유료 LLM을 사용하지 않는다.

공개 규칙은 원본 고지를 포함해 로컬에만 저장하며 Git·앱 이미지에 포함하지 않는다. 외부 서비스·제품으로 배포할 경우 규칙별 라이선스를 별도로 검토해야 한다. 현재 프로젝트는 본인 PC의 로컬 실행 범위를 유지한다.

## 프로젝트 저장

프로젝트 카탈로그, 사용자 ZIP, 검사 기록은 Python 표준 라이브러리 SQLite로 로컬 저장한다. 별도 DB 서버는 필요 없다. 수동 실행의 기본 파일은 `data/projects.sqlite3`이며 `PATCHLENS_DATA_DIR`로 디렉터리를 지정할 수 있다. 테스트는 임시 디렉터리를 사용한다.

Compose는 `project-data` 볼륨을 `/data`에 마운트한다. `docker compose down`이나 이미지 재빌드는 프로젝트 데이터를 보존한다. `docker compose down --volumes`는 검사 입력 볼륨뿐 아니라 사용자 프로젝트와 모든 검사 기록도 삭제하므로 전체 초기화를 의도할 때만 사용한다.

PatchLens의 Compose 프로젝트 이름은 `patchlens`, 기본 데이터 볼륨은 `patchlens-project-data`다. 제품 이름 변경 전의 데이터 볼륨을 계속 쓰려면 `.env`의 `PATCHLENS_PROJECT_VOLUME`에 기존 볼륨 이름을 지정할 수 있다. 기존 `VULNGUARD_DATA_DIR`와 `VULNGUARD_SCAN_VOLUME` 환경변수도 호환용으로 읽으며, 새 `PATCHLENS_` 설정이 우선한다. 고정 평가 자료의 과거 패키지 좌표·스냅샷 ID는 재현성 식별자로 보존한다.

기본 프로젝트는 시작 시 4개를 자동 등록하며 삭제 API에서도 보호한다. 업로드 ZIP은 검사·미리보기 때만 임시 디렉터리에 풀고 정리한다. 프로세스 종료로 남은 RUNNING 기록은 다음 실행에서 INTERRUPTED로 표시한다. 모델 키는 이 데이터 파일에 저장하지 않는다.

## 개발 중 문제 확인

- Docker 연결 오류는 `docker version`의 Server 응답과 Docker Desktop/Engine 실행 상태를 확인한다.
- Compose의 웹 포트는 `.env`의 `API_PORT`로 정하며 기본값은 8000이다. Windows의 예약 포트 범위에 8000이 포함되어 소켓 접근 권한 오류가 나면 사용 가능한 8080 등으로 변경하고 Compose를 다시 실행한다. 예약 범위는 `netsh interface ipv4 show excludedportrange protocol=tcp`로 확인한다. `API_PORT=8080`인 경우 웹 주소는 `http://127.0.0.1:8080`이다.
- `/api/v1/health`의 `osv_ready`가 false이면 백엔드가 지정한 `ghcr.io/google/osv-scanner:v2.7.1` 태그가 준비됐는지 확인한다. 다른 버전의 이미지가 있어도 대체하지 않는다. Compose와 CI의 다운로드 태그는 백엔드의 `OSV_IMAGE`와 같아야 한다.
- 앱이 unhealthy이거나 분석이 실패하면 `docker compose logs app scanner-assets scanner-image osv-image`로 확인한다. 키가 설정된 환경에서는 `docker compose config`의 전체 출력을 공유하지 않는다.
- `SEMGREP_RULES_NOT_READY`·`BASELINE_RULESET_PREPARATION_FAILED`이면 Docker 이미지와 공개 규칙 준비 명령을 확인한다. `OSV_DATABASE_UNAVAILABLE`이면 공식 DB 연결·용량·시간 한계를 확인하고 필요한 생태계를 미리 준비한다.
- 이전 Windows 체크아웃에 CRLF 파일이 남아 골든셋 해시가 불일치하면 작업물을 보존하고 LF로 체크아웃된 별도 작업 폴더에서 확인한다. `.gitattributes`가 새 체크아웃의 LF를 고정한다. 기대 정답이나 해시를 실행 결과에 맞춰 바꾸지 않는다.

## 질문형 골든셋 검증

프로젝트 가상환경에서 `python -m evaluation.cli validate`로 보관 원천과 정답 재현을 확인한다.
`python -m evaluation.cli show --task QA-COUNT-008 --with-answer`는 채점기 측 검수용이다.
`evaluation/README.md`에 다섯 유형·원천·입력/정답 경계·비교 규칙이 있다.
앱 이미지는 정답 CSV/snap을 포함하지 않으므로 데이터셋 검증은 개발 환경에서 수행한다.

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
