import { useEffect, useState } from 'react'

type Row = Record<string, unknown>
type Report = {
  status: string; stop_reason: string; mode: string
  findings: Row[]; dependencies: Row[]; reviews: Row[]; limitations: string[]
  trace: Row[]; usage: { latency_ms: number; model_calls: number; input_tokens: number; output_tokens: number; cost_usd: number | null }
}
type DemoRecord = {
  run_id: string; recorded_at: string; models: { plan: string; review: string }
  confusion: Record<string, number>
  usage: { model_calls: number; input_tokens: number; output_tokens: number; cost_usd: number }
  case_results: { case_id: string; scope_cwe: string; expected_vulnerability_exists: boolean; predicted: boolean; label: string }[]
}
type Scan = { scan_id: string; status: string; report?: Report }
type Approval = { ticket: string; sha256: string; preview: Report }
type Evaluation = { mode?: string; counts?: Record<string, number>; metrics?: Row; tasks?: { task_id: string; status: string; result_pass: boolean | null; trajectory_pass: boolean | null; latency_ms: number | null; cost_usd: number | null }[] }

async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch('/api/v1' + path, {
    ...(body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
    signal: AbortSignal.timeout(10000),
  })
  if (!response.ok) throw new Error('요청을 처리하지 못했습니다. 입력과 실행 환경을 확인해 주세요.')
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export default function App() {
  const [baseline, setBaseline] = useState<DemoRecord | null>(null)
  const [health, setHealth] = useState('API 연결 확인 중')
  const [sample, setSample] = useState('owasp')
  const [mode, setMode] = useState('A')
  const [file, setFile] = useState<File | null>(null)
  const [consent, setConsent] = useState(false)
  const [scan, setScan] = useState<Scan | null>(null)
  const [approval, setApproval] = useState<Approval | null>(null)
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let mounted = true
    api<{ status: string; phase: number; scanner_ready: boolean; llm_ready: boolean }>('/health')
      .then(value => {
        if (value.status !== 'ok' || value.phase !== 1) throw new Error('지원하지 않는 API')
        if (mounted) setHealth('API 연결 정상 · 스캐너 ' + (value.scanner_ready ? '준비됨' : '설치 필요') + ' · AI ' + (value.llm_ready ? '설정됨' : '설정 필요'))
      }).catch(() => { if (mounted) setHealth('API 연결을 확인해 주세요') })
    api<DemoRecord>('/demo/baseline').then(value => { if (mounted && value.run_id) setBaseline(value) }).catch(() => {})
    api<Evaluation>('/evaluation').then(value => { if (mounted) setEvaluation(value) }).catch(() => {})
    return () => { mounted = false }
  }, [])

  const running = scan?.status === 'RUNNING'
  const scanId = scan?.scan_id
  useEffect(() => {
    if (!running || !scanId) return
    let active = true
    const timer = window.setInterval(() => {
      api<Scan>('/scans/' + scanId).then(value => { if (active) setScan(value) })
        .catch(() => { if (active) setError('진행 상태를 불러오지 못했습니다.') })
    }, 700)
    return () => { active = false; window.clearInterval(timer) }
  }, [running, scanId])

  async function start() {
    setBusy(true); setError(''); setApproval(null)
    try {
      let source: Row = { sample }
      if (file) {
        if (file.size > 8 * 1024 * 1024) throw new Error('ZIP은 8MB 이하로 선택해 주세요.')
        const bytes = new Uint8Array(await file.arrayBuffer())
        let binary = ''
        for (const byte of bytes) binary += String.fromCharCode(byte)
        source = { zip_base64: btoa(binary) }
      }
      setScan(await api<Scan>('/scans', { ...source, mode, private_source: true, external_llm_consent: consent }))
    } catch (cause) { setError(cause instanceof Error ? cause.message : '분석 요청 실패') }
    finally { setBusy(false) }
  }

  async function exportReport(approved: boolean) {
    if (!scan || !approval) return
    try {
      const response = await fetch('/api/v1/scans/' + scan.scan_id + '/export', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticket: approval.ticket, sha256: approval.sha256, approved }),
      })
      if (!response.ok) throw new Error('승인 요청이 만료되었거나 일치하지 않습니다.')
      if (approved) {
        const url = URL.createObjectURL(await response.blob())
        const link = document.createElement('a')
        link.href = url; link.download = 'vulnguard-report.json'; link.click()
        URL.revokeObjectURL(url)
      }
      setApproval(null)
    } catch (cause) { setError(cause instanceof Error ? cause.message : '내보내기 실패') }
  }

  const report = scan?.report
  return (
    <main className="shell">
      <header><a className="brand" href="/">VulnGuard <span>AI</span></a><span className="phase">MINI PROJECT</span></header>
      <section className="hero">
        <p className="eyebrow">근거로 확인하는 보안 점검</p>
        <h1>점검하고,<br /><em>과정을 확인합니다.</em></h1>
        <p className="intro">Java·MyBatis 코드와 Maven 의존성을 읽기 전용으로 분석합니다.</p>
        <p role="status" className="connection">{health}</p>
      </section>
      <section className="panel" aria-label="발표 기준 사전 시연">
        <h2>발표 기준 사전 시연</h2>
        {baseline ? <>
          <p>고정 기록: <strong>{baseline.run_id}</strong> · {baseline.recorded_at}</p>
          <p>계획 {baseline.models.plan} · 검토 {baseline.models.review}</p>
          <p>{Object.entries(baseline.confusion).map(([name, count]) => name + ' ' + count).join(' · ')}</p>
          <p>실제 AI {baseline.usage.model_calls}회 · 입력 {baseline.usage.input_tokens} / 출력 {baseline.usage.output_tokens}토큰 · 비용 추정 USD {baseline.usage.cost_usd.toFixed(6)}</p>
          <table><thead><tr><th>공개 사례</th><th>CWE</th><th>공식 정답</th><th>실제 탐지</th><th>판정</th></tr></thead><tbody>
            {baseline.case_results.map(row => <tr key={row.case_id}><td>{row.case_id}</td><td>{row.scope_cwe}</td><td>{String(row.expected_vulnerability_exists)}</td><td>{String(row.predicted)}</td><td>{row.label}</td></tr>)}
          </tbody></table>
          <p><a href={'https://github.com/gh-develop/2026-AI-MINI-PROJECT2/blob/main/demo/baselines/' + encodeURIComponent(baseline.run_id) + '/presentation.md'}>이 기록을 근거로 만든 설명자료</a></p>
          <p>아래 현재 실행 결과는 이 사전 기록을 덮어쓰지 않습니다.</p>
        </> : <p>사전 시연 기준 기록을 준비하고 있습니다.</p>}
      </section>
      <section className="panel" aria-label="분석 시작">
        <h2>보안 점검</h2>
        <label>예제 <select value={sample} onChange={event => setSample(event.target.value)} disabled={!!file}>
          <option value="owasp">OWASP 공개 사례 6개</option><option value="jdbc">JDBC 입력 결합 예제</option><option value="jdbc-safe">JDBC 바인딩 예제</option><option value="log4j">Log4j 2.14.1 예제</option>
        </select></label>
        <label>또는 ZIP 파일 <input type="file" accept=".zip" onChange={event => setFile(event.target.files?.[0] ?? null)} /></label>
        <label>실행 구성 <select value={mode} onChange={event => setMode(event.target.value)}>
          <option value="A">A · 스캐너만</option><option value="B">B · 스캐너 + AI 검토 1회</option><option value="C">C · 계획 후 실행 에이전트</option>
        </select></label>
        <p>기본 제한: 16단계 · AI 최대 3회 · 30,000토큰 · 120초. DB와 장기기억은 사용하지 않습니다.</p>
        {file && mode !== 'A' && <label><input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} /> 비공개 프로젝트의 정규화된 근거를 외부 AI로 전송하는 데 동의합니다.</label>}
        <div className="actions"><button onClick={start} disabled={busy || running}>{busy ? '요청 중…' : '분석 시작'}</button>
          {running && <button onClick={() => { void api('/scans/' + scanId + '/cancel', {}).catch(() => setError('취소 요청 실패')) }}>취소 요청</button>}</div>
        {error && <p role="alert">{error}</p>}
        {scan && <p>분석 상태: <strong>{scan.status}</strong></p>}
      </section>
      {report && <section className="panel" aria-label="분석 결과">
        <h2>현재 실행 결과</h2>
        <p>현재 실행 ID: {scan.scan_id} · 발표 기준 기록과 별도로 확인합니다.</p>
        <p>종료 사유: {report.stop_reason} · 발견 {report.findings.length}건</p>
        <p>지연 {report.usage.latency_ms}ms · AI 호출 {report.usage.model_calls}회 · 입력 {report.usage.input_tokens} / 출력 {report.usage.output_tokens}토큰 · LLM 비용 {report.usage.cost_usd === null ? '미확인' : '$' + report.usage.cost_usd.toFixed(6)}</p>
        <p>스캐너 경고는 검토가 필요한 후보입니다. 실제 취약점 확정을 뜻하지 않습니다.</p>
        {report.limitations.length > 0 && <p>분석 한계: {report.limitations.join(', ')}</p>}
        {report.findings.map((finding, index) => <pre key={index}>{JSON.stringify(finding, null, 2)}</pre>)}
        {report.dependencies?.some(dep => dep.status === 'UNRESOLVED_VERSION') && <p>버전을 확인하지 못한 의존성은 안전 판정을 내리지 않았습니다.</p>}
        <details><summary>AI 검토 결과</summary><pre>{JSON.stringify(report.reviews, null, 2)}</pre></details>
        <details><summary>실행 계획과 TRACE</summary><pre>{JSON.stringify(report.trace, null, 2)}</pre></details>
        <button onClick={() => { void api<Approval>('/scans/' + scan.scan_id + '/export-request', {}).then(setApproval).catch(() => setError('내보내기 요청 실패')) }}>보고서 내보내기 요청</button>
        {approval && <div role="dialog" aria-label="보고서 내보내기 승인">
          <h3>이 보고서를 내려받으시겠어요?</h3>
          <p>아래 내용을 확인한 후 승인해 주세요.</p>
          <details><summary>내보낼 내용 미리보기</summary><pre>{JSON.stringify(approval.preview, null, 2)}</pre></details>
          <div className="actions"><button onClick={() => { void exportReport(true) }}>승인하고 다운로드</button><button onClick={() => { void exportReport(false) }}>거절</button></div>
        </div>}
      </section>}
      <section className="panel" aria-label="평가 결과">
        <h2>고정 정답 60개 평가</h2>
        <p>SAST 20 · SCA 20 · 하네스 10 · 가드레일 10. 실제 실행한 보고서만 표시합니다.</p>
        {evaluation?.counts ? <>
          <p>측정 구성: {evaluation.mode ?? '미확인'} · A는 AI를 사용하지 않는 스캐너 평가입니다. 실제 LLM이 필요한 B/C의 40개 태스크는 모델 설정 전까지 미실행입니다.</p>
          <p>{Object.entries(evaluation.counts).map(([key, value]) => key + ' ' + value).join(' · ')}</p>
          <div className="table-wrap"><table><thead><tr><th>TASK</th><th>상태</th><th>결과</th><th>궤적</th><th>지연 ms</th><th>LLM USD</th></tr></thead><tbody>
            {evaluation.tasks?.map(row => <tr key={row.task_id}><td>{row.task_id}</td><td>{row.status}</td><td>{String(row.result_pass)}</td><td>{String(row.trajectory_pass)}</td><td>{row.latency_ms ?? '미측정'}</td><td>{row.cost_usd ?? '미확인'}</td></tr>)}
          </tbody></table></div>
        </> : <p>평가 보고서가 아직 준비되지 않았습니다.</p>}
      </section>
      <footer>계획 후 실행 · 읽기 전용 · 결과와 궤적을 함께 검증</footer>
    </main>
  )
}
