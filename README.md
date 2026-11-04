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

## 실행 환경

Python 3.12, Node 24 LTS, npm, Docker가 필요하다. Docker는 Semgrep 격리에만 사용하며 DB/Compose는 없다.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
docker pull semgrep/semgrep:1.183.0
cd frontend
npm ci --ignore-scripts
cd ..
```

두 터미널에서 각각 실행:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm run dev
```

UI http://127.0.0.1:5173 · API http://127.0.0.1:8000/docs. Ctrl+C로 종료.
Linux/macOS에서는 python3 -m venv .venv와 .venv/bin/python을 사용한다.

기본 A 모드는 키 없이 실제 Semgrep + 고정 예제 SCA 또는 OSV로 분석한다. C 모드의 실제 AI 실행은 환경에 OPENAI_API_KEY와 OPENAI_MODEL을 설정해야 한다. .env.example은 설명용이며 자동 로드하지 않는다. PowerShell의 $env:변수명 / Linux export로 설정한다. 키는 저장소나 입력창에 넣지 않는다.

## 화면에서 확인할 순서

1. JDBC 예제와 A를 선택하고 분석 시작.
2. 발견 후보의 파일/라인/룰/근거와 TRACE 확인.
3. 보고서 내보내기 요청 → 내용 미리보기 → 승인 또는 거절.
4. 고정 정답 60개 평가 표에서 결과/궤적/지연 확인.
5. AI를 설정했다면 C로 실행해 계획과 검토 호출/사용량 확인.
6. ZIP 입력은 8MB/200개 파일 이하 Java/XML/MD/TXT/JSON만 허용한다. 비공개 프로젝트의 외부 AI 전송은 별도 동의가 필요하다.

## 실제 평가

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

GitHub 저장소 Settings에서 Secret OPENAI_API_KEY, Variable OPENAI_MODEL 및 위 3개 가격 변수를 설정한다. 키는 코드나 채팅으로 전달하지 않는다.
Actions → Mini project checks → Run workflow → run_llm=true를 명시적으로 선택할 때만 실제 유료 호출을 허용한다. 자동 push/PR 검증에는 키를 전달하지 않는다.
B/C 합계 최대 160회 모델 호출, 각 탐지 태스크당 30,000토큰/120초 상한이다. 모델/가격에 따라 비용이 달라진다. 실제 모델 비교는 1회 실행이며 반복 실험은 별도다.
