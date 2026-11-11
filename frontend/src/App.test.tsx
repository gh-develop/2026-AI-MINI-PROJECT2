import { render, screen, fireEvent } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'

const defaults = [
  'OWASP Benchmark Java',
  'JDBC SQL Injection',
  'JDBC Parameter Binding',
  'Log4j 2.14.1',
].map((name, index) => ({
  id: ['owasp', 'jdbc', 'jdbc-safe', 'log4j'][index],
  name,
  description: '검사 예제',
  is_default: true,
  sample: 'example',
  latest_scan: null,
  origin: '교육용',
  created_at: '2026-11-05T00:00:00Z',
  source_url: '',
}))
beforeEach(() => {
  window.location.hash = '/projects'
})
afterEach(() => vi.unstubAllGlobals())
function setup(ready = true) {
  const mock = vi.fn().mockImplementation(async (url: string) => ({
    ok: true,
    status: 200,
    json: async () => {
      if (url.endsWith('/health')) return { scanner_ready: true, llm_ready: ready }
      if (url.endsWith('/projects')) return defaults
      if (url.includes('/files')) return [{ path: 'Example.java', size: 16 }]
      if (url.includes('/scans?')) return []
      if (url.endsWith('/scans'))
        return { scan_id: 'scan-test', status: 'RUNNING', project_id: 'owasp' }
      if (url.endsWith('/scans/scan-test'))
        return { scan_id: 'scan-test', status: 'RUNNING', project_id: 'owasp' }
      return { status: 'NOT_READY' }
    },
  }))
  vi.stubGlobal('fetch', mock)
  return mock
}
async function openProject() {
  fireEvent.click(await screen.findByRole('button', { name: 'OWASP Benchmark Java' }))
  await screen.findByRole('button', { name: '검사 시작' })
}

test('기본 예제 네 개가 프로젝트 목록에 표시되고 검색할 수 있다', async () => {
  setup()
  render(<App />)
  await screen.findByRole('button', { name: 'OWASP Benchmark Java' })
  expect(screen.getAllByText('미검사')).toHaveLength(4)
  expect(screen.queryByRole('link', { name: '질문형 골든셋' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('프로젝트 검색'), { target: { value: 'Log4j' } })
  expect(screen.queryByRole('button', { name: 'OWASP Benchmark Java' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Log4j 2.14.1' })).toBeInTheDocument()
})
test('기본 프로젝트 정보에서 삭제가 차단된다', async () => {
  const mock = setup()
  render(<App />)
  await openProject()
  fireEvent.click(screen.getByRole('tab', { name: '프로젝트 정보' }))
  expect(screen.getByRole('button', { name: '삭제 불가' })).toBeDisabled()
  expect(mock.mock.calls.some((args) => args[1]?.method === 'DELETE')).toBe(false)
})
test('프로젝트 ID로 단일 에이전트 검사를 요청한다', async () => {
  const mock = setup()
  render(<App />)
  await openProject()
  fireEvent.click(screen.getByRole('button', { name: '검사 시작' }))
  await screen.findByText('에이전트가 프로젝트를 분석하고 있습니다')
  const call = mock.mock.calls.find((args) => args[0] === '/api/v1/scans')
  expect(JSON.parse(call?.[1].body as string)).toEqual({
    project_id: 'owasp',
    external_llm_consent: false,
  })
})
test('AI 설정이 없으면 검사 시작은 막고 프로젝트 등록은 제공한다', async () => {
  setup(false)
  render(<App />)
  await openProject()
  expect(screen.getByRole('button', { name: '검사 시작' })).toBeDisabled()
  expect(screen.getByText('AI 설정 필요')).toBeInTheDocument()
})
test('신규 프로젝트 등록에 이름과 ZIP을 안내한다', async () => {
  setup()
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: '신규 프로젝트' }))
  expect(screen.getByRole('dialog', { name: '신규 프로젝트' })).toBeInTheDocument()
  expect(screen.getByLabelText('소스 ZIP 파일')).toHaveAttribute('accept', '.zip')
  expect(screen.getByRole('button', { name: '프로젝트 등록' })).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: '취소' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})
test('ZIP 등록은 프로젝트만 만들고 실제 검사는 동의 후에 시작한다', async () => {
  const mock = setup()
  const custom = {
    ...defaults[0],
    id: 'custom',
    name: '내 서비스',
    is_default: false,
    sample: null,
    filename: 'service.zip',
  }
  let created = false
  mock.mockImplementation(async (url: string, options?: RequestInit) => ({
    ok: true,
    status: 200,
    json: async () => {
      if (url.endsWith('/health')) return { scanner_ready: true, llm_ready: true }
      if (url.endsWith('/projects')) {
        if (options?.method === 'POST') {
          created = true
          return custom
        }
        return created ? [...defaults, custom] : defaults
      }
      if (url.includes('/files') || url.includes('/scans?')) return []
      return { scan_id: 'scan-custom', status: 'RUNNING', project_id: 'custom' }
    },
  }))
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: '신규 프로젝트' }))
  fireEvent.change(screen.getByPlaceholderText('예: 결제 서비스'), {
    target: { value: '내 서비스' },
  })
  const file = new File(['class Example {}'], 'service.zip', { type: 'application/zip' })
  Object.defineProperty(file, 'arrayBuffer', {
    value: async () => new TextEncoder().encode('zip-content').buffer,
  })
  fireEvent.change(screen.getByLabelText('소스 ZIP 파일'), { target: { files: [file] } })
  fireEvent.submit(screen.getByRole('button', { name: '프로젝트 등록' }).closest('form')!)
  await screen.findByRole('heading', { name: '내 서비스' })
  expect(mock.mock.calls.some((args) => args[0] === '/api/v1/scans')).toBe(false)
  fireEvent.click(screen.getByRole('button', { name: '검사 시작' }))
  const start = screen.getByRole('button', { name: '동의하고 검사 시작' })
  expect(start).toBeDisabled()
  expect(screen.getByText(/최소 발췌\(한 번에 최대 40줄\)/)).toBeInTheDocument()
  expect(screen.getByRole('checkbox')).toHaveAccessibleName(/최소 소스 발췌/)
  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.click(start)
  await screen.findByText('에이전트가 프로젝트를 분석하고 있습니다')
  const call = mock.mock.calls.find((args) => args[0] === '/api/v1/scans')
  expect(JSON.parse(call?.[1].body as string)).toEqual({
    project_id: 'custom',
    external_llm_consent: true,
  })
})
test('API 장애를 정상 연결로 표시하지 않는다', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
  render(<App />)
  expect(await screen.findByText('API 연결을 확인해 주세요.')).toBeInTheDocument()
  expect(screen.queryByText('분석 준비 완료')).not.toBeInTheDocument()
})
