import { render, screen, fireEvent } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

afterEach(() => vi.unstubAllGlobals())

function setup() {
  const mock = vi.fn().mockImplementation(async (url: string) => ({
    ok: true, status: 200, json: async () => url.endsWith('/health')
      ? { status: 'ok', phase: 1, scanner_ready: true, llm_ready: false }
      : url.endsWith('/evaluation') ? { status: 'NOT_READY' }
      : { scan_id: 'scan-test', status: 'RUNNING' },
  }))
  vi.stubGlobal('fetch', mock)
  return mock
}

test('실제 API 준비 상태와 평가 미실행을 구분한다', async () => {
  setup()
  render(<App />)
  expect(await screen.findByText(/API 연결 정상/)).toBeInTheDocument()
  expect(screen.getByText(/평가 보고서가 아직 준비되지/)).toBeInTheDocument()
  expect(screen.getByText('고정 정답 60개 평가')).toBeInTheDocument()
})

test('선택한 스캐너 구성을 서버에 전달한다', async () => {
  const mock = setup()
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: '분석 시작' }))
  expect(await screen.findByText('RUNNING')).toBeInTheDocument()
  const call = mock.mock.calls.find(args => args[0] === '/api/v1/scans')
  expect(JSON.parse(call?.[1].body as string).mode).toBe('A')
})

test('API 장애를 정상 연결로 표시하지 않는다', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
  render(<App />)
  expect(await screen.findByText('API 연결을 확인해 주세요')).toBeInTheDocument()
})
