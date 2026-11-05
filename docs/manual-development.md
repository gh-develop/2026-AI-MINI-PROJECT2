# Python/Node를 직접 설치하는 개발 환경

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

수동 실행에서는 .env를 자동으로 읽지 않는다. 실제 AI를 사용하려면 PowerShell의 `$env:OPENAI_API_KEY` 또는 bash/zsh의 `export OPENAI_API_KEY` 등으로 환경변수를 설정한다. 모델과 비용 변수는 .env.example을 참고한다. 키를 명령 이력이나 저장소에 기록하지 않도록 편집기/IDE의 비공개 환경 설정을 사용한다.
