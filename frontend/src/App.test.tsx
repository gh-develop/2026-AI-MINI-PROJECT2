import { render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

afterEach(() => vi.unstubAllGlobals())

test('실제 health 응답에 따라 API 연결 상태를 표시한다', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ status: 'ok', phase: 0, scanner_ready: false, llm_ready: false }),
  }))
  render(<App />)
  expect(await screen.findByText('API 연결 정상')).toBeInTheDocument()
  expect(screen.getByText('60개 태스크 계획')).toBeInTheDocument()
  expect(screen.getByText('아직 준비되지 않음')).toBeInTheDocument()
})

test('API 장애를 정상 연결로 표시하지 않는다', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
  render(<App />)
  expect(await screen.findByText('API 연결을 확인해 주세요')).toBeInTheDocument()
})

test('아직 지원하지 않는 응답을 연결 정상으로 표시하지 않는다', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: 'ok', phase: 2 }) }))
  render(<App />)
  expect(await screen.findByText('API 연결을 확인해 주세요')).toBeInTheDocument()
})
