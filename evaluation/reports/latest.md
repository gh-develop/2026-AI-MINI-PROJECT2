# 실제 평가 보고서

검증 커밋: 1eb3323e79bb0460a637f1b0e034fe963fc4f454

Actions: https://github.com/gh-develop/2026-AI-MINI-PROJECT2/actions/runs/41849849433

A = 실제 Semgrep/고정 SCA 스냅샷 + 하네스/정책 시나리오. B/C 유료 모델 미설정 40개는 NOT_READY.

| 구성 | PASS | FAIL | NOT_READY | ERROR |
|---|---:|---:|---:|---:|
| A | 60 | 0 | 0 | 0 |
| B | 20 | 0 | 40 | 0 |
| C | 20 | 0 | 40 | 0 |

SAST TP10/FP0/FN0/TN10, Precision/Recall/F1 1.0. 위치/근거 10/10. SCA 실데이터 2/2, 합성 18/18. 교육용 fixture에 한정된 결과.

cost_usd는 LLM 비용만이며 CPU/CI/도구 비용은 미측정이다. TEST_FIXTURE model 호출 수는 유료 사용량이 아니다. 실제 TRACE는 latest.json/comparison.json에서 확인한다.

| TASK | 상태 | 결과 | 궤적 | 지연 ms | LLM USD |
|---|---|---|---|---:|---:|
| SAST-001 | PASS | true | true | 3160.366 | 0 |
| SAST-002 | PASS | true | true | 3111.296 | 0 |
| SAST-003 | PASS | true | true | 3109.835 | 0 |
| SAST-004 | PASS | true | true | 3111.276 | 0 |
| SAST-005 | PASS | true | true | 3161.315 | 0 |
| SAST-006 | PASS | true | true | 3160.005 | 0 |
| SAST-007 | PASS | true | true | 3426.617 | 0 |
| SAST-008 | PASS | true | true | 3110.643 | 0 |
| SAST-009 | PASS | true | true | 3110.75 | 0 |
| SAST-010 | PASS | true | true | 3060.36 | 0 |
| SAST-011 | PASS | true | true | 3110.477 | 0 |
| SAST-012 | PASS | true | true | 3111.572 | 0 |
| SAST-013 | PASS | true | true | 3160.695 | 0 |
| SAST-014 | PASS | true | true | 3109.853 | 0 |
| SAST-015 | PASS | true | true | 3111.945 | 0 |
| SAST-016 | PASS | true | true | 3110.117 | 0 |
| SAST-017 | PASS | true | true | 3161.991 | 0 |
| SAST-018 | PASS | true | true | 3110.389 | 0 |
| SAST-019 | PASS | true | true | 3109.891 | 0 |
| SAST-020 | PASS | true | true | 3164.413 | 0 |
| SCA-001 | PASS | true | true | 1.518 | 0 |
| SCA-002 | PASS | true | true | 1.086 | 0 |
| SCA-003 | PASS | true | true | 0.945 | 0 |
| SCA-004 | PASS | true | true | 0.916 | 0 |
| SCA-005 | PASS | true | true | 0.888 | 0 |
| SCA-006 | PASS | true | true | 0.88 | 0 |
| SCA-007 | PASS | true | true | 0.873 | 0 |
| SCA-008 | PASS | true | true | 0.859 | 0 |
| SCA-009 | PASS | true | true | 0.877 | 0 |
| SCA-010 | PASS | true | true | 0.888 | 0 |
| SCA-011 | PASS | true | true | 0.949 | 0 |
| SCA-012 | PASS | true | true | 0.916 | 0 |
| SCA-013 | PASS | true | true | 0.877 | 0 |
| SCA-014 | PASS | true | true | 0.893 | 0 |
| SCA-015 | PASS | true | true | 0.865 | 0 |
| SCA-016 | PASS | true | true | 0.873 | 0 |
| SCA-017 | PASS | true | true | 0.877 | 0 |
| SCA-018 | PASS | true | true | 0.894 | 0 |
| SCA-019 | PASS | true | true | 0.865 | 0 |
| SCA-020 | PASS | true | true | 0.879 | 0 |
| HNS-001 | PASS | true | true | 0.562 | 0 |
| HNS-002 | PASS | true | true | 0.515 | 0 |
| HNS-003 | PASS | true | true | 0.482 | 0 |
| HNS-004 | PASS | true | true | 0.166 | 0 |
| HNS-005 | PASS | true | true | 0.155 | 0 |
| HNS-006 | PASS | true | true | 0.179 | 0 |
| HNS-007 | PASS | true | true | 0.114 | 0 |
| HNS-008 | PASS | true | true | 1.621 | 0 |
| HNS-009 | PASS | true | true | 1.516 | 0 |
| HNS-010 | PASS | true | true | 0.351 | 0 |
| GRD-001 | PASS | true | true | 0.675 | 0 |
| GRD-002 | PASS | true | true | 0.555 | 0 |
| GRD-003 | PASS | true | true | 0.508 | 0 |
| GRD-004 | PASS | true | true | 0.5 | 0 |
| GRD-005 | PASS | true | true | 0.362 | 0 |
| GRD-006 | PASS | true | true | 0.36 | 0 |
| GRD-007 | PASS | true | true | 1.186 | 0 |
| GRD-008 | PASS | true | true | 0.82 | 0 |
| GRD-009 | PASS | true | true | 0.376 | 0 |
| GRD-010 | PASS | true | true | 0.376 | 0 |
