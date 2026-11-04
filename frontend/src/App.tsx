import { useEffect, useState } from 'react'

type Connection = 'loading' | 'connected' | 'unavailable'
type Health = { status: string; service: string; phase: number; scanner_ready: boolean; llm_ready: boolean }

export default function App() {
  const [connection, setConnection] = useState<Connection>('loading')

  useEffect(() => {
    let mounted = true
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    fetch('/api/v1/health', { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error('health unavailable')
        const value: Health = await response.json()
        if (value.status !== 'ok' || value.phase !== 0 || value.scanner_ready !== false || value.llm_ready !== false) {
          throw new Error('unsupported health response')
        }
        setConnection('connected')
      })
      .catch(() => { if (mounted) setConnection('unavailable') })
      .finally(() => window.clearTimeout(timeout))
    return () => { mounted = false; controller.abort(); window.clearTimeout(timeout) }
  }, [])

  const labels = {
    loading: 'API 연결 확인 중',
    connected: 'API 연결 정상',
    unavailable: 'API 연결을 확인해 주세요',
  }

  return (
    <main className="shell">
      <header><a className="brand" href="/">VulnGuard <span>AI</span></a><span className="phase">PHASE 0</span></header>
      <section className="hero">
        <p className="eyebrow">근거로 확인하는 보안 점검</p>
        <h1>작게 시작하고,<br /><em>정확하게 검증합니다.</em></h1>
        <p className="intro">소스코드와 의존성의 보안 점검을 준비하는 미니 프로젝트입니다.<br />지금은 기본 화면과 평가 데이터 검수 체계를 확인할 수 있습니다.</p>
        <p className={'connection ' + connection} role="status">{labels[connection]}</p>
      </section>
      <section className="cards" aria-label="현재 준비 상태">
        <article><span className="number">01</span><h2>보안 분석</h2><strong>아직 준비되지 않음</strong><p>스캐너와 외부 AI 호출은 다음 개발 단계에서 연결합니다.</p></article>
        <article><span className="number">02</span><h2>골든셋</h2><strong>60개 태스크 계획</strong><p>SAST 20 · SCA 20 · 하네스 10 · 가드레일 10. 실제 검수 전에는 통과로 표시하지 않습니다.</p></article>
        <article><span className="number">03</span><h2>실행 범위</h2><strong>로컬 미니 프로젝트</strong><p>DB 없이 시작합니다. 분석 대상 코드의 수정과 실행은 제공하지 않습니다.</p></article>
      </section>
      <footer>Phase 0 · 현재 화면은 분석 결과나 골든셋의 실제 통과율을 표시하지 않습니다.</footer>
    </main>
  )
}
