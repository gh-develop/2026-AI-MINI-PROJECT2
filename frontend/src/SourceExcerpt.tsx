import { useEffect, useState } from 'react'
import { api, type Row } from './api'
import { Icon } from './ui'

export type SourceContext = {
  available: boolean
  file: string
  origin: 'scan_snapshot' | 'current_source'
  message?: string
  focus_start?: number
  focus_end?: number
  truncated?: boolean
  lines?: { number: number; text: string; highlight: boolean }[]
}
export default function SourceExcerpt({
  finding,
  scanId,
  onFile,
}: {
  finding: Row
  scanId?: string
  onFile?: (path: string, start?: number, end?: number) => void
}) {
  const saved = finding.source_context as SourceContext | undefined
  const [loaded, setLoaded] = useState<SourceContext | null>(null),
    [error, setError] = useState('')
  useEffect(() => {
    if (saved || !scanId || !finding.id) return
    let active = true
    api<SourceContext>(
      '/scans/' +
        encodeURIComponent(scanId) +
        '/findings/' +
        encodeURIComponent(String(finding.id)) +
        '/context',
    )
      .then((value) => {
        if (active) setLoaded(value)
      })
      .catch(() => {
        if (active)
          setError('코드를 불러오지 못했습니다. 프로젝트의 소스 파일 탭에서 확인해 주세요.')
      })
    return () => {
      active = false
    }
  }, [saved, scanId, finding.id])
  const context = saved ?? loaded
  return (
    <section className="code-evidence" aria-label="문제가 표시된 소스 코드">
      <div className="code-evidence-heading">
        <div>
          <Icon name="code" size={16} />
          <h4>문제가 표시된 위치</h4>
        </div>
        {context?.available && onFile && (
          <button
            className="text-button"
            onClick={() => onFile(context.file, context.focus_start, context.focus_end)}
          >
            전체 파일에서 보기 →
          </button>
        )}
      </div>
      <p className="code-location">
        {String(finding.file ?? context?.file ?? '파일 정보 없음')}
        {context?.focus_start
          ? ` · ${context.focus_start}${context.focus_end !== context.focus_start ? '–' + context.focus_end : ''}행`
          : finding.start_line
            ? ` · ${finding.start_line}행`
            : ''}
      </p>
      {!context ? (
        <p className="code-note">
          {error ||
            (scanId
              ? '코드를 불러오는 중입니다…'
              : '이 기록에는 코드 미리보기가 없습니다. 프로젝트에서 소스 파일을 확인해 주세요.')}
        </p>
      ) : !context.available ? (
        <p className="code-note">
          {context.message ?? '정확한 코드 줄을 확인할 수 없습니다. 파일 전체를 확인해 주세요.'}
        </p>
      ) : (
        <>
          <p
            className={
              'code-note ' + (context.origin === 'current_source' ? 'current-source-warning' : '')
            }
          >
            {context.origin === 'scan_snapshot'
              ? '검사 당시 저장한 코드입니다. 강조한 줄이 검사 도구가 표시한 위치입니다.'
              : '이전 기록에 검사 당시 코드가 없어 현재 프로젝트 파일을 표시합니다. 검사 후 파일이 바뀌었다면 당시 결과와 다를 수 있습니다.'}
          </p>
          <pre className="code-excerpt">
            {context.lines?.map((line) => (
              <div
                key={line.number}
                className={line.highlight ? 'highlighted-line' : ''}
                aria-label={line.highlight ? `${line.number}행 · 검사에서 표시한 줄` : undefined}
              >
                <span className="line-marker">{line.highlight ? '›' : ' '}</span>
                <span className="line-number">{line.number}</span>
                <code>{line.text || ' '}</code>
              </div>
            ))}
          </pre>
          {context.truncated && (
            <p className="code-note">
              긴 코드의 일부만 표시했습니다. 전체 파일에서 나머지 코드를 확인하세요.
            </p>
          )}
        </>
      )}
    </section>
  )
}
