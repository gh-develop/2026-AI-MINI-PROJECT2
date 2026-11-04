# Phase 0 API 계약

GET /api/v1/health → HTTP 200

```json
{
  "status": "ok",
  "service": "VulnGuard AI",
  "phase": 0,
  "message": "기본 API가 실행 중입니다. 취약점 분석 기능은 아직 준비되지 않았습니다.",
  "scanner_ready": false,
  "llm_ready": false
}
```

외부 연결이나 DB 상태를 뜻하지 않는다. 스캔·업로드·프로젝트 쓰기 API는 미구현이며 404다. 키·환경변수 값·서버 파일 경로는 반환하지 않는다.
