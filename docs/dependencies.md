# 개발 도구·의존성 확인

2026-11-04 공식 PyPI/npm 레지스트리의 버전·Python/Node 조건·라이선스 메타데이터를 확인했다.

- Python >=3.11, CI Python 3.12. Node >=22.12, CI Node 24.22.2.
- FastAPI 0.162.0, Pydantic 2.14.2: MIT. Uvicorn 0.54.0: BSD-3-Clause.
- pytest 9.2.0, Ruff 0.17.3, mypy 2.4.1: MIT. httpx 0.28.1: BSD 계열.
- React/React DOM 19.3.1, Vite 8.3.5, Vitest 5.1.0, ESLint: MIT.
- TypeScript 5.9.3 (typescript-eslint와의 peer 범위 호환): Apache-2.0. 직접 버전은 pyproject.toml/package.json에 고정한다.
- GitHub Actions에서 실제 해결한 frontend/package-lock.json과 backend/requirements.lock.txt를 고정했다. npm ci로 재설치를 검증한다.

공식 문서: [FastAPI 테스트](https://fastapi.tiangolo.com/tutorial/testing/), [Vite 실행 조건](https://vite.dev/guide/).

분석 대상의 의존성 설치나 빌드는 실행하지 않는다. CI 설치는 이 개발 저장소 자체의 도구만 대상으로 한다. 스캐너와 LLM 의존성은 Phase 0에 추가하지 않았다.

## 후속 구현

Semgrep Community Edition 1.183.0 컨테이너를 고정하고 실행 보고서에 실제 이미지 digest와 룰 해시를 기록한다. httpx 0.28.1을 런타임 의존성으로 사용한다. 외부 LLM은 Responses HTTP API로 연결하므로 추가 에이전트 프레임워크/SDK/DB 의존성을 넣지 않았다. .env 예시는 자동 로딩하지 않는다.
