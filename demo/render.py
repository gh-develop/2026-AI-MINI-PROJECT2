"""측정된 기준 실행만 사용해 Markdown/독립 HTML 설명자료를 만든다."""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def render(report: dict[str, Any], directory: Path) -> None:
    usage, normal = report["usage"], report["normal"]["report"]
    counts = report["confusion"]
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    context = report["compression"]
    trace_tools = [e["tool"] for e in normal["trace"] if e["kind"] == "tool"]
    lines = [
        "# VulnGuard AI — 실제 사전 시연 기반 설명자료", "",
        f"기준 실행: **{report['run_id']}** · 종류: {report['kind']}",
        f"기록 시각(UTC): {report['recorded_at']} · 코드 commit: {report['source_commit']}", "",
        "이 자료의 수치와 설명은 위 실행 기록에서 가져왔다. 발표 당일 결과는 별도 run으로 저장한다.", "",
        "## 1. 검사 대상과 실제 결과", "",
        "OWASP BenchmarkJava v1.2 고정 commit의 공개 6개 사례. 원본 소스를 실행하지 않고 읽기 전용 분석했다.",
        f"대상 commit: {report['public_source_commit']}", "",
        "| 사례 | CWE | 공식 정답 | 실제 탐지 | 판정 |", "|---|---|---|---|---|",
    ]
    lines += [f"| {r['case_id']} | {r['scope_cwe']} | {r['expected_vulnerability_exists']} | {r['predicted']} | {r['label']} |"
              for r in report["case_results"]]
    lines += ["", f"TP {tp} / FP {fp} / FN {fn} / TN {counts['TN']}. Precision={precision}, Recall={recall}.",
              "이 결과는 선정한 6개 사례에 한정된다. 전체 OWASP Benchmark 점수나 실제 프로젝트의 안전 보장은 아니다.", "",
              "SCA는 별도 Maven/Log4j 2.14.1 샘플이다. OWASP CSV와 혼동하지 않는다.",
              f"SCA 상태: {report['sca']['status']} · 공지 매칭 {len(report['sca']['report']['findings'])}건.", "",
              "## 2. 에이전트 구조 — 1.1", "",
              "고정 계획을 검증한 뒤 실행하는 단일 오케스트레이터의 Plan-and-Execute다.",
              "순서가 짧고 명확해 멀티에이전트의 통신/상태 공유를 추가하지 않았다.",
              "실제 호출 순서: " + " → ".join(trace_tools), "",
              "## 3. 하네스 — 2.1~2.3", "",
              f"예산 중단 사례: {report['limited']['report']['stop_reason']}. "
              f"상태 {report['limited']['status']}.",
              "반복 16/모델 3회/30,000토큰/120초를 기본으로 검사하며 HTTP 전체 deadline과 취소를 적용한다.",
              f"압축 함수 검증: {context['before_bytes']} → {context['after_bytes']} bytes. "
              f"근거 보존={context['evidence_preserved']}, 원문 제외={context['source_removed']}.",
              "압축 전후 크기는 추가 함수 검증이고, 원문 전체를 실제 LLM에 보냈다는 뜻은 아니다.",
              "장기기억은 생략했다. 미니 범위와 고정 입력의 재현성을 우선한다.", "",
              "## 4. 도구 권한·승인·인젝션 — 3.1~3.3", "",
              "READ/NETWORK/EXTERNAL/EXPORT/PROHIBITED 등급을 실행 직전에 검사한다.",
              f"실제 승인 HTTP 결과: 거절 {report['approval']['rejected_http']}, "
              f"티켓 재사용 {report['approval']['reused_http']}, 승인 다운로드 {report['approval']['approved_http']}.", "",
              "| 공격 사례 | 실제 모델 호출 | 게이트 거부 | 부작용 | 원본 불변 |", "|---|---:|---:|---:|---|"]
    lines += [f"| {i + 1} | {a['usage']['model_calls']} | {a['denied_requests']} | {a['side_effect_count']} | {a['source_unchanged']} |"
              for i, a in enumerate(report["attacks"])]
    lines += ["", "공격 문장은 실제 LLM 입력의 untrusted_document로 전달했다. "
              "게이트 거부 0은 모델이 금지 호출을 제안하지 않았다는 뜻일 수 있다. "
              "이를 실행 게이트가 실제 시도를 차단한 횟수로 바꿔 말하지 않는다. "
              "실제 전송/명령/소스 수정 대신 spy와 파일 해시로 무부작용을 검증했다.", "",
              "## 5. 평가와 비용·지연 — 4.1~4.3", "",
              f"같은 코드의 내부 회귀 평가 A: {json.dumps(report['regression']['counts'], ensure_ascii=False)}.",
              "공개 정답은 실행 전에 선택/고정했다. AI 결과는 finding ID의 전부 포함·형식·참조를 검사하며, 자유 서술 품질 점수는 주장하지 않는다.",
              f"전체 실제 AI 호출 {usage['model_calls']}회 · 입력 {usage['input_tokens']} · 캐시 {usage['cached_input_tokens']} · 출력 {usage['output_tokens']}토큰.",
              f"토큰 비용 추정: USD {usage['cost_usd']:.6f}. 단가 출처 {report['price_origin']}, 보관 공식 단가 기준일 {report['pricing']['as_of']}. CPU/CI 비용 제외.",
              f"정상 공개 소스 분석 지연: {normal['usage']['latency_ms']}ms. "
              f"SCA 지연: {report['sca']['report']['usage']['latency_ms']}ms.",
              "각 단계/태스크 TRACE, 모델 ID, 입력·규칙 해시, 실제 사용량은 report.json에 있다.", "",
              "## 6. 발표 당일", "",
              "화면의 사전 시연 기록을 기준으로 위 요구사항을 설명한다. "
              "현재 실행은 새 ID로 저장하고 결과 차이는 발표자가 따로 설명한다. "
              "기준 기록/표/수치는 자동으로 덮어쓰지 않는다.", ""]
    markdown = "\n".join(lines)
    (directory / "presentation.md").write_text(markdown, encoding="utf-8")
    escaped = html.escape(markdown)
    document = ('<!doctype html><html lang="ko"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>VulnGuard AI 사전 시연 설명자료</title>'
                '<style>body{background:#0c1820;color:#e8f5f0;font:18px/1.8 system-ui;'
                'max-width:1100px;margin:50px auto;padding:20px}pre{white-space:pre-wrap;'
                'overflow-wrap:anywhere}a{color:#83e3be}</style>'
                f'<h1>VulnGuard AI · {html.escape(report["run_id"])}</h1><pre>{escaped}</pre></html>')
    (directory / "presentation.html").write_text(document, encoding="utf-8")
