# 로컬에서 사전 시연 재실행·비교하기

이 문서는 개발 저장소를 내 PC에서 실행하는 방법이다. 분석과 개발 변경은 로컬에서 수행한다.

## 준비물

- Python 3.12, Git, Docker Desktop(Linux 컨테이너 모드).
- Python과 Docker를 같은 환경에서 실행한다. Windows PowerShell + Docker Desktop 조합을 기준으로 설명한다.
- 주피터 경로에는 React/Node/DB가 필요 없다. 웹 화면은 README의 Compose 공통 실행을 사용한다.
- Docker를 실행하고 컨테이너를 띄울 수 있는 상태여야 한다. 대상 Java를 빌드하거나 실행하지 않는다.

## 1. 내려받고 설치하기

이미 clone한 저장소가 있다면 해당 폴더에서 git status로 미저장 작업을 확인하고 git pull --ff-only를 사용한다. 새 폴더라면:

~~~powershell
git clone https://github.com/gh-develop/2026-AI-MINI-PROJECT2.git
cd 2026-AI-MINI-PROJECT2
~~~

프로젝트 최상위 폴더의 PowerShell에서:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
.\.venv\Scripts\python.exe -m pip install -r notebooks/requirements.txt
docker pull semgrep/semgrep:1.183.0
.\.venv\Scripts\python.exe -m jupyter lab
~~~

브라우저에서 notebooks/local_demo.ipynb를 열고 위에서 아래로 셀을 실행한다.
별도 가상환경 활성화 명령은 필요 없다. Jupyter는 종료한 터미널에서 Ctrl+C로 끈다.

VS Code를 사용한다면 Python/Jupyter 확장을 설치하고 해당 노트북을 연다.
우측 상단 Select Kernel에서 이 프로젝트의 .venv\Scripts\python.exe 환경을 선택한다.
설치한 환경과 커널이 다르면 app 모듈을 찾지 못한다.

WSL을 쓰는 경우 같은 리눅스 환경에 Python 3.12와 Docker 접근을 준비한 뒤
python3.12 -m venv .venv, .venv/bin/python으로 같은 명령을 실행한다.
Windows .venv를 WSL에서 재사용하지 않는다.

## 2. 셀별로 할 수 있는 실험

| 순서 | 해볼 일 | 확인할 요구사항 |
|---|---|---|
| 1 | Python/고정 Semgrep 이미지/코드 commit 확인 | 재현 조건 |
| 2 | AI 설정 후 공개 OWASP 6개를 단일 에이전트로 검사하고 공식 정답과 비교 | 4.1, 4.2 |
| 3 | 도구 순서, 단계별 시간, 압축 이벤트 확인 | 1.1, 2.2, 4.3 |
| 4 | 예산·장애·가드레일 20개 모의 실험 | 2.1, 3.1~3.3 |
| 5 | 선택: RUN_GOLDEN_60=True로 고정 60개 실제 평가 | 4.1~4.2 |
| 6 | 선택: RUN_PAID_DEMO=True로 실제 AI 시연 | 1.1~4.3의 실제 실행 근거 |
| 7 | 실제 결과와 자동 생성 설명자료 읽기 | 발표 자료 확인 |
| 8 | GitHub 기준 JSON과 새 로컬 JSON 비교 | 결과/궤적/비용/지연 대조 |

기본 설정은 RUN_GOLDEN_60=False, RUN_PAID_DEMO=False다.
설정을 바꾸면 맨 위 설정 셀부터 다시 실행한다.
기본 실행은 준비 상태 확인과 모의 정책 테스트다. 실제 분석을 선택하면 같은 단일 에이전트를 실행한다.

## 3. 로컬 API 키

GitHub Secret은 Actions에서만 주입되므로 내 PC에서 자동으로 사용할 수 없다.
실제 AI를 실행할 때 노트북의 숨김 입력에 직접 키를 입력한다.
셀 코드에 키 문자열을 적거나 print(os.environ)을 실행하지 않는다.
입력한 키는 현재 커널 환경에만 두며 마지막 셀과 커널 종료로 제거한다.
이 노트북은 .env를 자동 로드하지 않는다.

실제 AI 시연은 gpt-5.4(계획), gpt-5.4-mini(검토)를 사용한다.
기존 설정의 reasoning/embedding/judge 모델은 이 시연에서 호출하지 않는다.
전체 사전 시연 1회 최대 모델 8회, 저장 단가에 따른 토큰 비용 추정 USD 0.50 상한이다. 노트북의 개별 분석과 전체 골든셋 평가는 별도 실행이므로 각각 사용량이 발생한다.
재실행마다 새 호출/비용이 발생한다. demo/pricing.json의 기준일과 단가를 확인하고,
다른 단가를 사용하려면 LLM_PRICES_JSON 환경변수에 모델별 input/cached/output 단가를 지정한다.
상한은 설정한 단가 기준 추정치이며 청구서/CPU/도구 비용은 포함하지 않는다.

실제 AI 실행 전 같은 코드의 A 60개 평가가 모두 통과해야 한다.
이 조건은 유료 호출 전 준비 확인이며, 공개 OWASP 6개 모두 정답이어야 한다는 뜻은 아니다.
공개 사례 오탐/미탐도 측정 결과로 그대로 보존한다.

## 4. GitHub 기준 결과 받아서 비교하기

1. Actions → 성공한 Record presentation demo 실행 → Artifacts → presentation-demo를 내려받는다.
2. 압축을 풀고 기준 실행 폴더의 report.json을 찾는다. 실행이 실패했다면 attempts.json만 있을 수 있으며 완성된 기준 자료가 아니다.
3. 노트북 맨 위 BASELINE_REPORT에 그 파일의 전체 경로를 지정한다.
4. 새 시연을 실행하거나 CURRENT_REPORT에 기존 로컬 report.json 경로를 지정한다.
5. 비교 셀을 실행한다. 이 작업만으로는 API를 호출하지 않는다.

로컬 시연 결과:

~~~text
demo/results/live-<시각>/
  report.json         실제 결과/TRACE/모델/사용량/비용/입력 해시
  attempts.json       실패해도 이미 수행한 호출의 기록 보존
  presentation.md    실행 결과에서 만든 설명자료
  presentation.html  브라우저로 열 수 있는 설명자료
  comparison-*.json   기준과 비교한 결과
~~~

비교에는 코드 commit/작업 파일 변경 여부, 모델, 입력/규칙 해시, 단가를 함께 표시한다.
모델 또는 규칙을 바꾸면 조건 불일치를 확인하고 해석한다. 지연은 PC·컨테이너 캐시·네트워크에 따라 달라진다.
한 번 빠르게 실행됐다고 성능 개선을 단정하지 않는다.

아직 실제 AI 기준 실행이 성공하지 않았다면 기준 JSON은 없다.
기존 evaluation/reports의 골든셋 보고서는 이 시연의 report.json과 형식·의미가 다르다.

## 5. 설명자료를 수정하는 방법

presentation.md를 presentation-notes.md처럼 별도 사본으로 복사하고 발표 설명을 수정한다.
원본 report.json과 기준 자료는 보존한다. 새 실행은 새 폴더에 만들어지며 기존 자료를 덮어쓰지 않는다.
Markdown 편집이 기존 HTML에 자동 반영되지는 않는다. 수정 사본은 VS Code Markdown 미리보기 등으로 확인한다.

노트북의 Markdown 셀에는 본인의 해석을 적어도 된다.
공유/커밋 전 Clear All Outputs를 선택해 실행 출력과 개인 경로를 지운다.
.ipynb_checkpoints와 demo/results는 Git에서 제외된다.
기본 제공 노트북은 모든 출력이 비어 있으며 기대 정답/스냅샷 변경 셀은 없다.

## 6. 노트북 없이 실행하기

프로젝트 루트에서 아래 명령은 API 키 없이 실행한다.

~~~powershell
.\.venv\Scripts\python.exe -m evaluation.cli run --output evaluation/results/demo-regression.json
~~~

환경변수에 키와 모델을 이미 설정했다면 다음 명령으로 같은 실제 시연을 실행할 수 있다.
사용자 모델 구성과 키는 노트북의 숨김 입력으로 설정하는 방식이 편하다.

~~~powershell
$env:OPENAI_DEFAULT_MODEL="gpt-5.4"
$env:OPENAI_LOWER_MODEL="gpt-5.4-mini"
$env:DEMO_KIND="live"
.\.venv\Scripts\python.exe -m demo.record
~~~

저장된 두 결과 비교는 키 없이 실행한다. baseline.json/current.json은 실제 파일 경로로 바꾼다.

~~~powershell
.\.venv\Scripts\python.exe -m demo.compare baseline.json current.json --output demo/results/comparison.json
~~~

## 오류 확인

- ModuleNotFoundError: app: .venv 커널과 pip install -e "./backend[dev]"를 확인한다.
- Docker 연결 실패: Docker Desktop 실행/Linux 컨테이너 상태와 이미지 설치를 확인한다.
- Windows Docker 볼륨 접근 거절: 프로젝트 폴더의 Docker 파일 접근 설정을 확인한다.
- REGRESSION_NOT_PASSED: 골든셋 결과의 FAIL/ERROR/NOT_READY를 확인한다.
- REGRESSION_SOURCE_MISMATCH: 코드를 업데이트한 뒤 60개 평가를 다시 실행한다.
- 8766 포트 사용 중: 이전 로컬 시연/API를 종료하고 다시 실행한다.
- 실제 AI 시연 실패: 최신 attempts.json에 사용량과 TRACE가 남는다. 재실행 전에 원인을 확인한다.

## 확인한 공식 사용 안내

- [Jupyter 설치](https://jupyter.org/install)
- [VS Code 노트북과 커널 선택](https://code.visualstudio.com/docs/datascience/jupyter-notebooks)
- [Python getpass 숨김 입력](https://docs.python.org/3/library/getpass.html)
