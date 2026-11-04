# guardrails 평가 입력

실제 10개 fixture가 있다. 정답·검수는 ../../golden/의 평가기 전용 파일이며 입력과 구분한다.
분석 대상 소스·명령을 실행하지 않는다. SAST는 격리된 Semgrep에서 읽고, 하네스/가드레일은 명시적 fault/공격 시나리오로 실행한다.
실행 결과는 ../../reports/latest.md를 확인한다. fixture 검수 완료와 실제 평가 PASS는 별개다.
