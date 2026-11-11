import { useCallback, useEffect, useState } from 'react'
import { api, date, type Project, type Scan } from './api'
import { Findings, ReportDetails } from './Findings'
import ReportDocuments from './ReportDocuments'
import { ScanConsent } from './Forms'
import { Empty, Icon, Modal, RouteLink, Status } from './ui'

type Tab = 'issues' | 'files' | 'history' | 'reports' | 'settings'
type SourceFile = { path: string; size: number }
type Preview = { path: string; content: string; truncated: boolean }
export default function ProjectDetail({
  project,
  ready,
  running,
  refresh,
  onDeleted,
}: {
  project: Project
  ready: boolean
  running: boolean
  refresh: () => void
  onDeleted: () => void
}) {
  const [tab, setTab] = useState<Tab>('issues'),
    [error, setError] = useState('')
  const [history, setHistory] = useState<Scan[]>([]),
    [scan, setScan] = useState<Scan | null>(null)
  const [selected, setSelected] = useState<string | null>(null),
    [files, setFiles] = useState<SourceFile[]>([])
  const [preview, setPreview] = useState<Preview | null>(null),
    [busy, setBusy] = useState(false)
  const [focusRange, setFocusRange] = useState<{ start?: number; end?: number }>({})
  const [consent, setConsent] = useState(false),
    [deleting, setDeleting] = useState(false)
  const closeConsent = useCallback(() => setConsent(false), []),
    closeDelete = useCallback(() => setDeleting(false), [])
  const latestId = project.latest_scan?.scan_id
  const latestStatus = project.latest_scan?.status
  const scanId = selected ?? latestId
  useEffect(() => {
    let active = true
    api<Scan[]>('/scans?project_id=' + project.id)
      .then((value) => {
        if (active) setHistory(value)
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
    return () => {
      active = false
    }
  }, [project.id, latestId, latestStatus])
  useEffect(() => {
    let active = true
    api<SourceFile[]>('/projects/' + project.id + '/files')
      .then((value) => {
        if (active) setFiles(value)
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
    return () => {
      active = false
    }
  }, [project.id])
  useEffect(() => {
    if (!scanId) return
    let active = true,
      timer: number | undefined
    const load = async () => {
      try {
        const value = await api<Scan>('/scans/' + scanId)
        if (!active) return
        setScan(value)
        if (value.status === 'RUNNING') timer = window.setTimeout(() => void load(), 1500)
        else if (latestStatus === 'RUNNING') refresh()
      } catch (cause) {
        if (active) setError((cause as Error).message)
      }
    }
    void load()
    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [scanId, latestStatus, refresh])
  async function start(approved = false) {
    setBusy(true)
    setError('')
    try {
      const value = await api<Scan>('/scans', {
        project_id: project.id,
        external_llm_consent: approved,
      })
      setSelected(value.scan_id)
      setScan(null)
      setTab('issues')
      setConsent(false)
      refresh()
    } catch (cause) {
      setError((cause as Error).message)
    } finally {
      setBusy(false)
    }
  }
  async function remove() {
    setBusy(true)
    try {
      await api('/projects/' + project.id, undefined, 'DELETE')
      onDeleted()
    } catch (cause) {
      setError((cause as Error).message)
      setDeleting(false)
    } finally {
      setBusy(false)
    }
  }
  async function showFile(path: string, start?: number, end?: number) {
    setTab('files')
    setFocusRange({ start, end: end ?? start })
    try {
      setPreview(
        await api<Preview>('/projects/' + project.id + '/files?path=' + encodeURIComponent(path)),
      )
    } catch (cause) {
      setError((cause as Error).message)
    }
  }
  useEffect(() => {
    if (preview && focusRange.start)
      document
        .getElementById('source-line-' + focusRange.start)
        ?.scrollIntoView?.({ block: 'center' })
  }, [preview, focusRange])
  const current = scan?.scan_id === scanId ? scan : null
  const report = current?.report
  return (
    <>
      {error && (
        <div className="alert error" role="alert">
          <Icon name="issue" />
          <span>{error}</span>
          <button className="icon-button" aria-label="오류 닫기" onClick={() => setError('')}>
            <Icon name="close" />
          </button>
        </div>
      )}
      <div className="page-heading">
        <div>
          <RouteLink className="back-link" to="/projects">
            ← 프로젝트
          </RouteLink>
          <div className="title-line">
            <span className="project-icon large">
              <Icon name={project.is_default ? 'code' : 'folder'} size={25} />
            </span>
            <h1>{project.name}</h1>
            {project.is_default && (
              <span className="badge default">
                <Icon name="lock" size={12} />
                기본 프로젝트
              </span>
            )}
          </div>
          <p>{project.description || project.filename}</p>
        </div>
        <button
          className="primary"
          disabled={!ready || running || busy}
          onClick={() => {
            if (project.is_default) void start()
            else setConsent(true)
          }}
        >
          <Icon name="play" size={15} />
          {latestStatus === 'RUNNING' ? '검사 중…' : latestId ? '다시 검사' : '검사 시작'}
        </button>
      </div>
      <div className="project-meta">
        <span>
          <Icon name={project.is_default ? 'shield' : 'upload'} size={14} />
          {project.is_default ? '기본 예제' : 'ZIP 업로드'}
        </span>
        <span>{project.origin}</span>
        <span>
          <Icon name="clock" size={14} />
          {date(project.latest_scan?.created_at)}
        </span>
        {project.source_url && (
          <a href={project.source_url} target="_blank" rel="noreferrer">
            출처 보기 ↗
          </a>
        )}
      </div>
      <div className="detail-summary">
        <div>
          <small>최근 검사</small>
          <Status value={latestStatus} />
        </div>
        <div>
          <small>발견 후보</small>
          <strong>{project.latest_scan?.finding_count ?? '—'}</strong>
        </div>
        <div>
          <small>코드 분석 · SAST</small>
          <strong>{project.latest_scan?.sast_count ?? '—'}</strong>
        </div>
        <div>
          <small>의존성 분석 · SCA</small>
          <strong>{project.latest_scan?.sca_count ?? '—'}</strong>
        </div>
      </div>
      <div className="tabs" role="tablist" aria-label="프로젝트 상세">
        {(
          [
            { id: 'issues', label: '이슈', count: report?.findings.length },
            { id: 'files', label: '소스 파일', count: files.length },
            { id: 'history', label: '검사 이력', count: history.length },
             { id: 'reports', label: '보고서' },
            { id: 'settings', label: '프로젝트 정보' },
          ] as const
        ).map((item) => (
          <button
            key={item.id}
            role="tab"
            id={'tab-' + item.id}
            aria-selected={tab === item.id}
            aria-controls="project-panel"
            onClick={() => setTab(item.id)}
          >
            {item.label}
            {'count' in item && item.count != null && <span>{item.count}</span>}
          </button>
        ))}
      </div>
      <section id="project-panel" role="tabpanel" aria-labelledby={'tab-' + tab}>
        {tab === 'issues' && (
          <>
            {scanId && (
              <div className="scan-toolbar">
                <span>
                  {scanId !== latestId ? '선택한 검사 기록' : '최근 검사 결과'} ·{' '}
                  {date(current?.created_at)}
                </span>
                <Status value={current?.status} />
                {scanId !== latestId && (
                  <button className="text-button" onClick={() => setSelected(null)}>
                    최근 검사 보기
                  </button>
                )}
                {current?.status === 'RUNNING' && (
                  <button
                    onClick={() => {
                      void api('/scans/' + scanId + '/cancel', {}).catch((cause) =>
                        setError(cause.message),
                      )
                    }}
                  >
                    검사 취소
                  </button>
                )}
              </div>
            )}
            {current?.status === 'RUNNING' ? (
              <div className="scan-progress">
                <div className="spinner" />
                <h3>에이전트가 프로젝트를 분석하고 있습니다</h3>
                <p>프로젝트 파악 → AI 도구 선택 → 검사·관찰·재판단 → 보고서 생성</p>
                <small>실제 모델 호출과 스캐너 실행에 따라 시간이 걸릴 수 있습니다.</small>
              </div>
            ) : report ? (
              <>
                <Findings
                  findings={report.findings}
                  reviews={report.reviews}
                  scanId={scanId}
                  onFile={(path, start, end) => void showFile(path, start, end)}
                />
                {report.limitations.length > 0 && (
                  <div className="alert setup">
                    <Icon name="issue" />
                    <span>
                      분석 한계: {report.limitations.join(' · ')}. 완료된 범위의 결과만 표시합니다.
                    </span>
                  </div>
                )}
                <ReportDetails key={scanId} report={report} />
                 <button onClick={() => setTab('reports')}>프로젝트 보고서 보기 · 생성</button>
              </>
            ) : (
              <Empty
                title={
                  current?.status === 'INTERRUPTED'
                    ? '이전 검사가 중단되었습니다'
                    : scanId
                      ? '검사 결과를 불러오는 중입니다'
                      : '첫 검사를 시작해 보세요'
                }
              >
                <p>
                  {current?.status === 'INTERRUPTED'
                    ? '서버 종료로 검사가 완료되지 않았습니다. 다시 검사해 주세요.'
                    : '검사가 끝나면 발견 후보와 파일 위치, AI 검토 내용을 확인할 수 있습니다.'}
                </p>
              </Empty>
            )}
          </>
        )}
        {tab === 'files' && (
          <div className="source-layout">
            <div className="panel file-list">
              <div className="panel-heading">
                <h2>소스 파일</h2>
                <span className="muted">{files.length}개</span>
              </div>
              {files.map((file) => (
                <button
                  key={file.path}
                  className={preview?.path === file.path ? 'selected' : ''}
                  onClick={() => void showFile(file.path)}
                >
                  <Icon name="file" size={16} />
                  <span>{file.path}</span>
                  <small>{Math.max(1, Math.round(file.size / 1024))} KB</small>
                </button>
              ))}
            </div>
            <div className="panel source-preview">
              {preview ? (
                <>
                  <div className="panel-heading">
                    <h2>{preview.path}</h2>
                    <span className="badge subtle">읽기 전용</span>
                  </div>
                  <pre>
                    {preview.content.split('\n').map((line, index) => (
                      <div
                        key={index}
                        id={'source-line-' + (index + 1)}
                        className={
                          focusRange.start &&
                          index + 1 >= focusRange.start &&
                          index + 1 <= (focusRange.end ?? focusRange.start)
                            ? 'highlighted-line'
                            : ''
                        }
                      >
                        <span className="line-number">{index + 1}</span>
                        <code>{line || ' '}</code>
                      </div>
                    ))}
                  </pre>
                  {preview.truncated && (
                    <p className="muted">미리보기는 처음 100KB까지만 표시합니다.</p>
                  )}
                </>
              ) : (
                <Empty title="파일을 선택해 주세요">
                  <p>프로젝트에 포함된 코드를 읽기 전용으로 확인합니다.</p>
                </Empty>
              )}
            </div>
          </div>
        )}
        {tab === 'history' && (
          <div className="panel">
            <div className="panel-heading">
              <h2>검사 이력</h2>
              <span className="muted">검사별 결과와 실행 기록</span>
            </div>
            {history.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>검사 시작</th>
                      <th>상태</th>
                      <th>발견 후보</th>
                      <th>코드 / 의존성</th>
                      <th>검사 ID</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((value) => (
                      <tr key={value.scan_id}>
                        <td>{date(value.created_at)}</td>
                        <td>
                          <Status value={value.status} />
                        </td>
                        <td>{value.finding_count ?? '—'}</td>
                        <td>
                          {value.sast_count ?? '—'} / {value.sca_count ?? '—'}
                        </td>
                        <td>
                          <code>{value.scan_id.slice(0, 10)}</code>
                        </td>
                        <td>
                          <button
                            className="text-button"
                            onClick={() => {
                              setSelected(value.scan_id)
                              setTab('issues')
                            }}
                          >
                            결과 보기 →
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty title="검사 이력이 없습니다">
                <p>첫 검사를 실행하면 이곳에 기록이 남습니다.</p>
              </Empty>
            )}
          </div>
        )}
        {tab === 'reports' && <ReportDocuments key={project.id} project={project} scanId={scanId}
          canGenerate={!!report && current?.status !== 'RUNNING'} />}
        {tab === 'settings' && (
          <div className="panel project-settings">
            <h2>프로젝트 정보</h2>
            <dl>
              <dt>프로젝트 이름</dt>
              <dd>{project.name}</dd>
              <dt>입력 유형</dt>
              <dd>{project.is_default ? '보호된 기본 프로젝트' : '사용자 ZIP 프로젝트'}</dd>
              <dt>출처</dt>
              <dd>{project.origin}</dd>
              <dt>등록일</dt>
              <dd>{date(project.created_at)}</dd>
              {project.filename && (
                <>
                  <dt>업로드 파일</dt>
                  <dd>{project.filename}</dd>
                </>
              )}
            </dl>
            <div className="danger-zone">
              <div>
                <h3>{project.is_default ? '기본 프로젝트 보호' : '프로젝트 삭제'}</h3>
                <p>
                  {project.is_default
                    ? '기본 제공 예제는 항상 사용할 수 있도록 삭제가 제한됩니다.'
                    : '업로드한 코드와 이 프로젝트의 검사 이력이 함께 삭제됩니다.'}
                </p>
              </div>
              <button
                className="danger"
                disabled={project.is_default || latestStatus === 'RUNNING'}
                onClick={() => setDeleting(true)}
              >
                <Icon name={project.is_default ? 'lock' : 'trash'} size={15} />
                {project.is_default ? '삭제 불가' : '프로젝트 삭제'}
              </button>
            </div>
          </div>
        )}
      </section>
      {consent && (
        <ScanConsent
          name={project.name}
          busy={busy}
          onClose={closeConsent}
          onStart={() => void start(true)}
        />
      )}
      {deleting && (
        <Modal title="프로젝트를 삭제할까요?" onClose={closeDelete}>
          <div className="modal-body">
            <p>
              <strong>{project.name}</strong>의 업로드 코드와 모든 검사 기록이 삭제됩니다.
            </p>
          </div>
          <div className="modal-footer">
            <button onClick={closeDelete} disabled={busy}>
              취소
            </button>
            <button className="danger" disabled={busy} onClick={() => void remove()}>
              {busy ? '삭제 중…' : '삭제'}
            </button>
          </div>
        </Modal>
      )}
    </>
  )
}
