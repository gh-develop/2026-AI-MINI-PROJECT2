import { render, screen, fireEvent } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Findings, ReportDetails } from './Findings'
import { findingHelp } from './findingHelp'

afterEach(() => vi.unstubAllGlobals())
const finding = {
  id: 'one',
  kind: 'SAST',
  rule: 'jdbc-sqli',
  cwe: 'CWE-89',
  file: 'Example.java',
  start_line: 4,
  end_line: 4,
  review_status: 'CANDIDATE',
  source_context: {
    available: true,
    origin: 'scan_snapshot',
    file: 'Example.java',
    focus_start: 4,
    focus_end: 4,
    lines: [
      { number: 3, text: 'void demo() {', highlight: false },
      { number: 4, text: 'statement.executeQuery(input);', highlight: true },
    ],
  },
}
test('쉬운 문제 설명·영향·조치와 실제 코드 줄을 보여주며 전체 파일의 같은 위치로 연결한다', () => {
  const onFile = vi.fn()
  render(
    <Findings
      findings={[finding]}
      scanId="scan-one"
      onFile={onFile}
      reviews={[{ finding_id: 'one', verdict: 'REVIEW_REQUIRED', remediation: 'PARAMETERIZE' }]}
    />,
  )
  expect(screen.getByText(/SQL 명령을 입력값과 함께 조합/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: '문제 설명과 코드 보기' }))
  expect(screen.getByText('어떤 문제가 생길 수 있나요?')).toBeInTheDocument()
  expect(screen.getByText('어떻게 조치하면 되나요?')).toBeInTheDocument()
  expect(screen.getByText('statement.executeQuery(input);')).toBeInTheDocument()
  expect(screen.getByLabelText('4행 · 검사에서 표시한 줄')).toHaveClass('highlighted-line')
  expect(screen.getByText('SQL 문장과 입력값을 분리해 매개변수로 바인딩하기')).toBeInTheDocument()
  fireEvent.click(screen.getByText('탐지 규칙 · CWE · 검토 상태 자세히 보기'))
  expect(screen.getByText(/CWE는 문제 종류를 구분하는 번호/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: '전체 파일에서 보기 →' }))
  expect(onFile).toHaveBeenCalledWith('Example.java', 4, 4)
})
test('기존 기록은 현재 소스라는 안내를 표시하고 코드 문자열을 HTML로 실행하지 않는다', async () => {
  const old = { ...finding, source_context: undefined }
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        ...finding.source_context,
        origin: 'current_source',
        lines: [{ number: 4, text: '<script>alert(1)</script>', highlight: true }],
      }),
    }),
  )
  render(<Findings findings={[old]} scanId="old-scan" />)
  fireEvent.click(screen.getByRole('button', { name: '문제 설명과 코드 보기' }))
  expect(await screen.findByText(/현재 프로젝트 파일을 표시합니다/)).toBeInTheDocument()
  expect(screen.getByText('<script>alert(1)</script>')).toBeInTheDocument()
  expect(document.querySelector('script')).toBeNull()
})
test('라이브러리 매칭에는 패키지·버전·공지와 실제 영향 확인 안내를 보여준다', () => {
  render(
    <Findings
      findings={[
        {
          id: 'dep',
          kind: 'SCA',
          package: 'g:a',
          version: '1.0.0',
          advisory_ids: ['CVE-2021-44228'],
          review_status: 'ADVISORY_MATCH',
        },
      ]}
    />,
  )
  expect(screen.getByText(/g:a 1.0.0 버전이/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: '문제 설명과 코드 보기' }))
  expect(screen.getByText(/버전 일치만으로 공격 성공이 확인된 것은 아닙니다/)).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'CVE-2021-44228 ↗' })).toHaveAttribute(
    'href',
    'https://www.cve.org/CVERecord?id=CVE-2021-44228',
  )
})
test('체크섬·일반 난수 사용을 무조건 비밀번호·인증 취약점으로 단정하지 않는다', () => {
  expect(findingHelp({ rule: 'fast-password-hash' }).problem).toContain('일반적인 체크섬')
  expect(findingHelp({ rule: 'predictable-random' }).steps.join(' ')).toContain(
    '보안과 무관한 용도',
  )
  expect(findingHelp({ rule: 'unknown' }).impact).toContain('확정할 수 없습니다')
})

test('만료된 내보내기 승인은 닫고 다시 요청할 수 있도록 오류를 전달한다', async () => {
  const report = {
    status: 'COMPLETED',
    stop_reason: 'COMPLETED',
    pipeline: 'agent',
    findings: [],
    limitations: [],
    trace: [],
    usage: { latency_ms: 0, model_calls: 0, input_tokens: 0, output_tokens: 0, cost_usd: null },
  }
  const onError = vi.fn()
  vi.stubGlobal(
    'fetch',
    vi
      .fn()
      .mockImplementation(async (url: string) =>
        url.endsWith('/export-request')
          ? {
              ok: true,
              status: 200,
              json: async () => ({ ticket: 'expired', sha256: 'hash', preview: report }),
            }
          : { ok: false, status: 403 },
      ),
  )
  render(<ReportDetails report={report} scanId="saved" onError={onError} />)
  fireEvent.click(screen.getByRole('button', { name: '보고서 내보내기' }))
  fireEvent.click(await screen.findByRole('button', { name: '승인하고 다운로드' }))
  await vi.waitFor(() =>
    expect(onError).toHaveBeenCalledWith('내보내기 승인이 만료되었습니다. 다시 요청해 주세요.'),
  )
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: '보고서 내보내기' })).toBeEnabled()
})
