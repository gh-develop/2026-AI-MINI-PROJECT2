# 미니 프로젝트 API

GET /api/v1/health: API 생존과 scanner/LLM 설정 여부. scanner_ready는 고정 Docker 이미지가 로컬에 있는지이며 실제 분석 성공을 보장하지 않는다.

GET /api/v1/samples: 입력 예제 목록.
POST /api/v1/scans: sample 또는 zip_base64 중 하나, mode A/B/C, 예산, 외부 AI 전송 동의. 202 + scan_id.
GET /api/v1/scans: 메모리 실행 목록.
GET /api/v1/scans/{id}: 상태/결과/한계/종료 사유/usage/TRACE.
POST /api/v1/scans/{id}/cancel: 취소 플래그 설정. 실행기는 다음 검사에서 중단하고 프로세스를 정리한다.
POST /api/v1/scans/{id}/export-request: 정확한 내보낼 내용/해시/만료 티켓을 보여준다.
POST /api/v1/scans/{id}/export: ticket/sha256/approved. 승인 시 JSON, 거절 204, 재사용/불일치/만료 403.
GET /api/v1/evaluation: 보관된 실제 평가 JSON. 보고서 없으면 NOT_READY.

입력 오류는 원문을 되돌리지 않는 422. 과대 본문은 413, 교차 출처 변경 요청은 403.
로컬 단일 프로세스용이며 인증/운영 배포는 포함하지 않는다.
