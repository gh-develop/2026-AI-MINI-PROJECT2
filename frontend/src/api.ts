export type Row = Record<string, unknown>
export type Report = {
  status: string
  stop_reason: string
  pipeline: string
  architecture?: string
  coverage?: Record<string, string>
  scanner_runs?: {
    tool: string
    image?: string
    status: string
    rule_sets?: string[]
    rule_count?: number
    snapshot_id?: string
    rules_sha256?: string
    scanned_files?: string[]
    package_count?: number
    offline?: boolean
    databases?: Record<string, { sha256: string; downloaded_at?: string; snapshot_id?: string }>
  }[]
  project_profile?: {
    language_hints: string[]
    unsupported_sast_files: string[]
    unsupported_dependency_files: string[]
  }
  findings: Row[]
  dependencies?: Row[]
  reviews?: Row[]
  limitations: string[]
  trace: Row[]
  completed_stages?: string[]
  usage: {
    latency_ms: number
    model_calls: number
    input_tokens: number
    output_tokens: number
    cost_usd: number | null
  }
}
export type Scan = {
  scan_id: string
  project_id: string
  status: string
  created_at: string
  finished_at?: string
  finding_count: number | null
  sast_count: number | null
  sca_count: number | null
  report?: Report
}
export type Project = {
  id: string
  name: string
  description: string
  is_default: boolean
  sample: string | null
  filename: string | null
  created_at: string
  origin: string
  source_url: string
  latest_scan: Scan | null
}
export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const response = await fetch('/api/v1' + path, {
    method: method ?? (body === undefined ? 'GET' : 'POST'),
    ...(body === undefined
      ? {}
      : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
    signal: AbortSignal.timeout(20000),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(
      typeof error.detail === 'string'
        ? error.detail
        : '요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.',
    )
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
export async function encodeZip(file: File): Promise<string> {
  if (file.size > 8 * 1024 * 1024) throw new Error('ZIP 파일은 8MB 이하로 올려 주세요.')
  const bytes = new Uint8Array(await file.arrayBuffer())
  let binary = ''
  for (const byte of bytes) binary += String.fromCharCode(byte)
  return btoa(binary)
}
export const date = (value?: string | null) =>
  value
    ? new Intl.DateTimeFormat('ko-KR', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }).format(new Date(value))
    : '아직 검사하지 않음'
export const text = (value: unknown, fallback = '—') =>
  value == null || value === '' ? fallback : String(value)
