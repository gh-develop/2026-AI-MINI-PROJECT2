# 미니 프로젝트 API

GET /api/v1/health: API 생존과 scanner/LLM 설정 여부. semgrep_ready·osv_ready는 각 고정 Docker 이미지, rules_ready는 필수 규칙 스냅샷의 준비 여부다. scanner_ready는 이 세 값이 모두 참일 때 참이다. 실제 분석 성공·OSV 생태계 DB의 준비를 보장하지 않는다.

GET /api/v1/samples: 입력 예제 목록.
GET /api/v1/projects: 기본 4개와 사용자 프로젝트 목록. 최근 검사 상태·후보 수·시각·출처 포함. 미검사 후보 수는 null이다.
POST /api/v1/projects: name, description(선택), filename, zip_base64로 사용자 프로젝트 등록. ZIP 검증 후 로컬 저장한다. 이 단계는 모델을 호출하지 않는다.
GET /api/v1/projects/{id}: 프로젝트 정보와 최근 검사 요약.
GET /api/v1/projects/{id}/files: 소스 파일 경로·크기 목록. ?path=정확한파일경로를 주면 읽기 전용 UTF-8 미리보기(100KB 제한). 목록에 없는 경로는 404.
DELETE /api/v1/projects/{id}: 사용자 코드·검사 이력·저장 Markdown 보고서 삭제. 기본 프로젝트는 403, 검사/보고서 작성 중이면 409. 204 응답.
POST /api/v1/scans: project_id, 예산, external_llm_consent. 호환용 sample/zip_base64도 지원하며 입력은 하나만 지정한다. 기존 ZIP 직접 요청은 사용자 프로젝트도 생성한다. 단일 에이전트 실행만 제공하며 mode 필드는 허용하지 않는다. AI 설정이 없으면 503, 사용자 프로젝트의 외부 전송 동의가 없으면 403. 준비되면 202 + scan_id.
GET /api/v1/scans: 저장된 검사 목록. ?project_id=ID로 필터링. 프로젝트 ID, 생성·종료 시각, 상태, SAST/SCA 후보 수 포함.
GET /api/v1/scans/{id}: 상태/결과/한계/종료 사유/usage/TRACE.
GET /api/v1/scans/{id}/findings/{finding_id}/context: 해당 검출 항목의 파일·줄 번호·강조 범위·주변 소스. 새 검사는 report.findings[].source_context에 저장된 검사 당시 발췌를 반환한다. 이전 기록은 현재 소스에서 조회하고 origin=current_source로 구분한다. 경로/줄을 확인할 수 없으면 available=false이며 위치를 추측하지 않는다.
POST /api/v1/scans/{id}/cancel: 취소 플래그 설정. 실행기는 다음 검사에서 중단하고 프로세스를 정리한다.

JSON 다운로드용 `/export-request`·`/export` API는 제거되어 404를 반환한다. 구조화된 검사 결과 조회와 로컬 자동 보관은 유지한다.

Markdown 보고서는 `POST /api/v1/projects/{id}/reports/generate`로 비동기 작성을 요청한다. 서버 초안을 미리 본 후 `POST /api/v1/projects/{id}/report-drafts/{approval_request_id}/decision`에 sha256/approved만 전달한다. 승인한 서버 원문만 파일로 저장하고, 취소는 초안을 폐기한다. 목록은 `GET /api/v1/projects/{id}/reports`, 다시 열기는 `GET /api/v1/projects/{id}/reports/{report_id}`다. 상태 조회·취소·오류·권한·저장 계약은 [Markdown 보고서 API](markdown-reports.md)를 따른다.

입력 오류는 원문을 되돌리지 않는 422. 과대 본문은 413, 허용되지 않은 교차 출처 변경 요청은 설명을 담은 JSON detail과 함께 403을 반환한다. localhost/127.0.0.1로 실제 접속한 주소와 Origin이 일치하면 Compose의 공개 포트가 8080 등이어도 허용한다. 기존 로컬 개발 출처 5173·8000도 허용하며 외부 도메인이 Host와 Origin에 같이 들어온 경우는 허용하지 않는다.
로컬 단일 프로세스용이며 인증/운영 배포는 포함하지 않는다.

프로젝트·ZIP·완료 검사 결과는 `PATCHLENS_DATA_DIR/projects.sqlite3`에 저장한다. 기본 디렉터리는 프로젝트 루트의 `data`, Compose에서는 `/data` 영구 볼륨이다. 검사 시에만 ZIP을 임시 폴더로 해제하고 기존 격리 스캐너에 전달한다. 재시작 전 RUNNING 기록은 INTERRUPTED로 전환한다. Markdown 보고서 파일 저장에는 별도의 사용자 승인이 필요하다.

화면용 source_context는 AI 검토가 끝난 뒤 로컬에서 검사 결과에 추가하며 모델의 기본 컨텍스트에는 넣지 않는다. 별도로 AI가 read_project_file을 선택하면 사전 동의한 프로젝트 내부 소스·의존성 파일의 최소 발췌(40줄/6KB, 총 4회)를 전달할 수 있다. 소스 본문은 TRACE에 저장하지 않는다.

2026-11-06 후속 변경: 엔드포인트와 기존 입력 필드는 유지한다. ZIP은 언어 허용 목록 없이 UTF-8 텍스트 소스·의존성 프로젝트를 받되 실행 파일·시크릿·안전하지 않은 경로를 거절한다. 검사 보고서에 architecture, project_profile, decisions, coverage, scanner_runs가 추가되며 기존 필드는 유지한다. architecture는 dynamic-tools-v2다. scanner_runs에는 tool/image/status, Semgrep의 rule_sets/rule_count/snapshot_id/rules_sha256/custom_rules_sha256/scanned_files, OSV의 databases(생태계별 SHA-256·시점)/process_attempts/package_count/offline 등이 포함된다. 필드는 도구별로 다르며 과거 보고서는 이 값이 없을 수 있다.

실제 OSV-Scanner가 추출한 dependencies에는 ecosystem/package/version/file/status/lookup_status를 보존한다. 미확정 버전은 UNRESOLVED_VERSION, 환경 조건이 있는 requirements는 CONDITIONAL_DEPENDENCY, 도구가 로컬 패키지로 분류한 항목은 LOCAL_DEPENDENCY로 구분한다. 확정하지 못한 공지 ID는 unverified_advisory_ids로만 보존하고 확정 SCA findings에서 제외한다. 검사 미지원 파일·미해결 의존성·생략된 필수 검사·DB 갱신 실패는 PARTIAL로 보고한다. 도구 완료는 보안 안전 판정을 뜻하지 않는다.

기본 max_steps=32, max_llm_calls=6이며 사용자 지정 상한은 각각 64/8이다. Semgrep은 최대 2회, OSV 논리 호출은 1회, 추가 파일 조회는 4회다. 유료 사전 시연은 기존 3회/검사·총 8회 상한을 별도로 유지한다.

골든셋 화면 전용 `/api/v1/evaluation` API는 제거되어 404를 반환한다. 골든셋 생성·검증·평가는 개발용 노트북과 CLI를 사용한다.
