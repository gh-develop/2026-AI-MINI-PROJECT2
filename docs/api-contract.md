# 미니 프로젝트 API

GET /api/v1/health: API 생존과 scanner/LLM 설정 여부. scanner_ready는 고정 Docker 이미지가 로컬에 있는지이며 실제 분석 성공을 보장하지 않는다.

GET /api/v1/samples: 입력 예제 목록.
GET /api/v1/projects: 기본 4개와 사용자 프로젝트 목록. 최근 검사 상태·후보 수·시각·출처 포함. 미검사 후보 수는 null이다.
POST /api/v1/projects: name, description(선택), filename, zip_base64로 사용자 프로젝트 등록. ZIP 검증 후 로컬 저장한다. 이 단계는 모델을 호출하지 않는다.
GET /api/v1/projects/{id}: 프로젝트 정보와 최근 검사 요약.
GET /api/v1/projects/{id}/files: 소스 파일 경로·크기 목록. ?path=정확한파일경로를 주면 읽기 전용 UTF-8 미리보기(100KB 제한). 목록에 없는 경로는 404.
DELETE /api/v1/projects/{id}: 사용자 코드와 검사 이력 삭제. 기본 프로젝트는 403, 검사 중이면 409. 204 응답.
POST /api/v1/scans: project_id, 예산, external_llm_consent. 호환용 sample/zip_base64도 지원하며 입력은 하나만 지정한다. 기존 ZIP 직접 요청은 사용자 프로젝트도 생성한다. 단일 에이전트 실행만 제공하며 mode 필드는 허용하지 않는다. AI 설정이 없으면 503, 사용자 프로젝트의 외부 전송 동의가 없으면 403. 준비되면 202 + scan_id.
GET /api/v1/scans: 저장된 검사 목록. ?project_id=ID로 필터링. 프로젝트 ID, 생성·종료 시각, 상태, SAST/SCA 후보 수 포함.
GET /api/v1/scans/{id}: 상태/결과/한계/종료 사유/usage/TRACE.
GET /api/v1/scans/{id}/findings/{finding_id}/context: 해당 검출 항목의 파일·줄 번호·강조 범위·주변 소스. 새 검사는 report.findings[].source_context에 저장된 검사 당시 발췌를 반환한다. 이전 기록은 현재 소스에서 조회하고 origin=current_source로 구분한다. 경로/줄을 확인할 수 없으면 available=false이며 위치를 추측하지 않는다.
POST /api/v1/scans/{id}/cancel: 취소 플래그 설정. 실행기는 다음 검사에서 중단하고 프로세스를 정리한다.
POST /api/v1/scans/{id}/export-request: 정확한 내보낼 내용/해시/만료 티켓을 보여준다.
POST /api/v1/scans/{id}/export: ticket/sha256/approved. 승인 시 JSON, 거절 204, 재사용/불일치/만료 403.
GET /api/v1/evaluation: 단일 에이전트의 실제 평가 JSON. 보고서가 없거나 과거 구성의 보고서이면 NOT_READY.

입력 오류는 원문을 되돌리지 않는 422. 과대 본문은 413, 교차 출처 변경 요청은 403.
로컬 단일 프로세스용이며 인증/운영 배포는 포함하지 않는다.

프로젝트·ZIP·완료 보고서는 `PATCHLENS_DATA_DIR/projects.sqlite3`에 저장한다. 기본 디렉터리는 프로젝트 루트의 `data`, Compose에서는 `/data` 영구 볼륨이다. 검사 시에만 ZIP을 임시 폴더로 해제하고 기존 격리 스캐너에 전달한다. 재시작 전 RUNNING 기록은 INTERRUPTED로 전환한다. 과거 보고서도 기존 내보내기 승인 절차를 거친다.

소스 발췌는 에이전트의 AI 검토가 끝난 뒤 로컬에서 보고서에 추가한다. 모델 컨텍스트의 허용 항목에 source_context는 포함되지 않는다. 발췌가 담긴 보고서도 정확한 미리보기·해시·단일 사용 티켓을 승인한 뒤에만 내보낸다.
