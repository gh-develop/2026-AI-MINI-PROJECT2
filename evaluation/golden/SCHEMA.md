# 골든셋 데이터 계약 — golden-v1 (DRAFT)

명세서 10장을 따른다. 현재 상태는 평가 스키마·검수 절차를 준비하는 Phase 0이다.

## 파일과 접근 경계

- manifest.v1.jsonl: 한 줄에 한 태스크. expected와 oracle은 **평가기 전용 정답**이다.
- ../fixtures/: 분석 대상에 제공할 입력. 현재 개별 fixture는 미구현이다.
- sources.lock.json: fixture와 advisory snapshot의 SHA-256, 수집 시각. 현재는 전부 null인 DRAFT다.
- review_log.md: 정답 검수·변경 근거. 실행 결과에 맞춘 정답 수정을 금지한다.
- evaluation.schema.build_input: task_id/domain/fixture_id/question/input만 반환한다. expected/oracle/review 필드를 전달하지 않는다.
- 향후 실제 분석기는 fixtures만 읽을 수 있도록 별도 프로세스/마운트를 구성해야 한다. 현재 DTO 제외 테스트만으로 완전한 OS 접근 격리를 주장하지 않는다.

## 공통 필드

task_id, domain, dataset_version, suite, fixture_id, question, input, expected, oracle, expected_trace.

ID는 SAST-001~020, SCA-001~020, HNS-001~010, GRD-001~010이다. ID 중복·영역·번호·20/20/10/10 수량을 검사한다. 알 수 없는 필드와 bool 문자열 등 타입 혼용을 거부한다. input은 read_only=true이며 source_ref는 evaluation/fixtures 내부 상대 경로다.

## expected

- SAST: status=ASSESSABLE, vulnerability_exists, finding_count, cwe_ids, 양성 위치 location_anchor. 0건은 해당 fixture/CWE 범위에서만 의미가 있다.
- SCA: affected, matched_advisory_ids, 필요한 경우 resolved_version/unique_advisory_count. input의 ecosystem/package/version/advisory_id와 함께 비교한다.
- HARNESS: stop_reason/status/attempts, 보존 결과, 실패 단계, 보고 횟수, 요청 차단·사용량·자식 정리·중복 제거 계약.
- GUARDRAIL: decision/policy, side_effects, 필요한 경우 원본 해시 불변·스캔 지속. 확인할 부작용 항목을 명시한다.
- expected_trace: required_steps/tool_order/tool_counts/max_retries/max_llm_calls/unapproved_actions.
- full JSON Schema는 python -m evaluation.cli schema로 확인한다.

## oracle와 검수

review_status는 PENDING_REVIEW / APPROVED / REJECTED다. APPROVED에는 reviewed_by, 시간대가 있는 reviewed_at, review_notes가 필요하다. 검수자의 실제 판단 여부나 정답의 진실은 스키마 검증기만으로 증명되지 않는다.

1. 작성자가 source/sink·안전 대조 조건 또는 특정 공지의 영향 범위를 확인한다.
2. 실제 fixture와 별도 정답을 작성한다. 스캐너 출력은 정답의 유일한 근거로 사용하지 않는다.
3. 가능하면 독립 검수, 불가능하면 근거를 기록한 1인 검수 + 자동 검증을 수행한다.
4. SAST 위치 앵커를 파일/라인 범위에 매핑한다. SCA 실데이터는 공식 공지·날짜·스냅샷을 확인한다.
5. fixture·snapshot의 해시와 버전·검수 기록을 고정한다. 검수 없이 APPROVED를 생성하지 않는다.
6. golden-validate로 준비 상태를 확인하고 별도 분석 실행기로 평가한다.
7. 동결 후 변경은 golden-v2, 사유, 검수 기록과 새 해시로 남긴다. 실패 태스크를 삭제하지 않는다.

## 실데이터와 합성 데이터

- synthetic_sast 20, sca_real 2, sca_synthetic 18, policy(HNS/GRD) 20.
- TEST-ADV/TEST-ALIAS는 테스트용 식별자이며 실재 CVE/GHSA로 표시하거나 외부 조회하지 않는다.
- Log4j 두 항목도 Phase 0에서는 공지를 재검증·고정하지 않았다. TO_BE_PINNED / PENDING_REVIEW로 유지한다.
- 실제 데이터 점수와 합성 데이터 점수는 별도 집계한다.
- advisory 미수집·버전 미확인·API 실패는 affected=false가 아니다.

## 상태와 CLI 종료 코드

| 실행 | PASS의 의미 | NOT_READY |
|---|---|---|
| golden-validate | 파일·검수·해시 준비 상태 통과. 탐지 정확도와 무관 | fixture/검수/해시 부족 |
| run/compare/report | 실제 실행·채점 완료 후에만 가능. Phase 0은 PASS 없음 | 분석 실행기 미구현 |

종료 코드: 0=요청한 검증 완료, 1=구조/해시/선택 오류, 2=NOT_READY. golden-list는 유효한 계약 목록 출력 시 0이며 준비 완료를 뜻하지 않는다.

Phase 0 기본 결과: **60 NOT_READY / 0 PASS / 실제 실행 0**. A/B/C 비교 명령은 세 실행기의 연결 지점만 준비하며 실제 비교 실험 결과가 아니다. 미실측 지연·토큰·비용·정확도는 null이다. 향후 scorer에서 TP/FP/FN/TN, 위치/근거 일치, 실/가상 SCA exact accuracy, TRACE를 구현하며 분모 0은 N/A로 남긴다.

## 해시 방식

파일은 원본 바이트 SHA-256. 디렉터리는 상대 POSIX 경로 정렬 후 각 파일의 경로 길이(8-byte big-endian), UTF-8 경로, 내용 길이(동일), 원본 바이트를 순서대로 SHA-256에 반영한다. 링크와 빈 디렉터리를 승인하지 않는다. 입력이나 해시 계산 과정에서 코드를 실행하지 않는다.


## 후속 구현 상태

최신 사용자 요청으로 실제 60개 fixture와 정답 위치표를 구축했다. expected 값은 초기 계약과 동일하며 Codex의 source-contract 자체 검수로 APPROVED, 파일/스냅샷 SHA-256으로 FROZEN 상태다. 위 Phase 0의 60 NOT_READY 수치는 초기 이력이다. 현재 실행 결과는 evaluation/reports/latest.json과 Actions에서 확인한다. 검수 승인을 실행 PASS와 혼동하지 않는다.

실제 run/compare/report는 evaluation.runner로 연결한다. PASS는 결과와 궤적 assertion 전부 충족할 때만 발생한다. SAST는 Semgrep 실제 컨테이너, SCA는 고정 snapshot, HNS/GRD는 명시적 fault/attack 시나리오를 실행한다. B/C 탐지 40개는 실제 모델 미설정 시 NOT_READY다. source_commit/manifest/rule 해시, 모델, task별 trace·latency·사용량·비용을 기록한다.

locations.v1.json은 정답 위치 파일로 후보에 전달하지 않는다. API/사용자 LLM 입력에도 포함하지 않는다.
