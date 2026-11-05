import { useCallback, useEffect, useState } from 'react'
import { api, date, type Project, type Row, type Scan } from './api'
import { Findings } from './Findings'
import { NewProject } from './Forms'
import ProjectDetail from './ProjectDetail'
import Reports from './Reports'
import { Empty, Icon, RouteLink, Status } from './ui'

const navigation = [
  { id: 'overview', name: '개요', icon: 'grid' },
  { id: 'projects', name: '프로젝트', icon: 'folder' },
  { id: 'issues', name: '이슈', icon: 'issue' },
  { id: 'reports', name: '평가 · 시연', icon: 'chart' },
]
type Health = { scanner_ready: boolean; llm_ready: boolean }
export default function App() {
  const [route, setRoute] = useState(window.location.hash.slice(1) || '/projects')
  const [projects, setProjects] = useState<Project[]>([]),
    [health, setHealth] = useState<Health | null>(null)
  const [loaded, setLoaded] = useState(false),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0)
  const [creating, setCreating] = useState(false),
    [toast, setToast] = useState('')
  const [query, setQuery] = useState(''),
    [filter, setFilter] = useState('all')
  const [allFindings, setAllFindings] = useState<Row[]>([]),
    [issueLoading, setIssueLoading] = useState(false)
  const projectId = route.startsWith('/projects/') ? route.split('/')[2] : null
  const project = projects.find((value) => value.id === projectId)
  const page = projectId
    ? 'projects'
    : navigation.some((item) => '/' + item.id === route)
      ? route.slice(1)
      : 'projects'
  const ready = !!health?.llm_ready && health.scanner_ready
  const refresh = useCallback(() => setRevision((value) => value + 1), [])
  const closeCreate = useCallback(() => setCreating(false), [])
  function go(path: string) {
    window.location.hash = path
    setQuery('')
    setFilter('all')
    setError('')
  }
  useEffect(() => {
    const change = () => setRoute(window.location.hash.slice(1) || '/projects')
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    let active = true
    api<Health>('/health')
      .then((value) => {
        if (active) setHealth(value)
      })
      .catch(() => {
        if (active) setHealth(null)
      })
    api<Project[]>('/projects')
      .then((value) => {
        if (active) {
          setProjects(value)
          setLoaded(true)
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause.message)
          setLoaded(true)
        }
      })
    return () => {
      active = false
    }
  }, [revision])
  const running = projects.some((value) => value.latest_scan?.status === 'RUNNING')
  useEffect(() => {
    if (!running) return
    const timer = window.setInterval(refresh, 2000)
    return () => window.clearInterval(timer)
  }, [running, refresh])
  useEffect(() => {
    if (page !== 'issues') return
    let active = true
    Promise.resolve().then(() => {
      if (active) setIssueLoading(true)
    })
    Promise.all(
      projects
        .filter((value) => value.latest_scan)
        .map(async (value) => {
          const result = await api<Scan>('/scans/' + value.latest_scan!.scan_id)
          return (result.report?.findings ?? []).map((finding) => ({
            ...finding,
            project: value,
            scan_id: result.scan_id,
          }))
        }),
    )
      .then((value) => {
        if (active) setAllFindings(value.flat())
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
      .finally(() => {
        if (active) setIssueLoading(false)
      })
    return () => {
      active = false
    }
  }, [projects, page])
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), 4000)
    return () => window.clearTimeout(timer)
  }, [toast])
  const analyzed = projects.filter((value) => value.latest_scan?.finding_count != null).length
  const findings = projects.reduce(
    (total, value) => total + (value.latest_scan?.finding_count ?? 0),
    0,
  )
  const filtered = projects.filter(
    (value) =>
      (value.name + value.description).toLowerCase().includes(query.toLowerCase()) &&
      (filter === 'all' || (filter === 'default' ? value.is_default : !value.is_default)),
  )
  return (
    <div className="workspace">
      <button
        className="skip-link"
        type="button"
        onClick={() => {
          document.getElementById('main-content')?.focus()
        }}
      >
        본문으로 이동
      </button>
      <aside className="sidebar">
        <RouteLink className="brand" to="/projects" aria-label="PatchLens 프로젝트">
          <span className="brand-mark">
            <Icon name="shield" size={25} />
          </span>
          PatchLens<span className="brand-ai">AI</span>
        </RouteLink>
        <div className="workspace-label">
          <span className="avatar">L</span>
          <div>
            <strong>로컬 워크스페이스</strong>
            <small>개발 프로젝트 보안 점검</small>
          </div>
          <Icon name="lock" size={14} />
        </div>
        <p className="nav-label">WORKSPACE</p>
        <nav aria-label="주 메뉴">
          {navigation.map((item) => (
            <a
              key={item.id}
              aria-label={item.name}
              title={item.name}
              href={'#/' + item.id}
              onClick={(event) => {
                event.preventDefault()
                go('/' + item.id)
              }}
              aria-current={page === item.id ? 'page' : undefined}
              className={page === item.id ? 'active' : ''}
            >
              <Icon name={item.icon} />
              <span>{item.name}</span>
              {item.id === 'projects' && <b>{projects.length}</b>}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span className="badge subtle">
            <Icon name="shield" size={13} /> 읽기 전용 분석
          </span>
          <p>
            코드와 의존성을 검사하고
            <br />
            근거를 바탕으로 검토합니다.
          </p>
          <span className="muted">PatchLens · Local</span>
        </div>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>워크스페이스</span>
            <Icon name="chevron" size={13} />
            <a href={'#/' + page}>{navigation.find((item) => item.id === page)?.name}</a>
            {project && (
              <>
                <Icon name="chevron" size={13} />
                <strong>{project.name}</strong>
              </>
            )}
          </div>
          <div className="topbar-right">
            <span className={'connection ' + (ready ? 'ready' : '')} role="status">
              <span className="status-dot" />
              {!health
                ? 'API 연결 확인 필요'
                : ready
                  ? '분석 준비 완료'
                  : !health.llm_ready
                    ? 'AI 설정 필요'
                    : '스캐너 준비 필요'}
            </span>
            <span className="user-avatar">로컬</span>
          </div>
        </header>
        <main id="main-content" tabIndex={-1}>
          {error && (
            <div className="alert error" role="alert">
              <Icon name="issue" />
              <span>{error}</span>
              <button className="icon-button" aria-label="오류 닫기" onClick={() => setError('')}>
                <Icon name="close" />
              </button>
            </div>
          )}
          {!ready && (
            <div className="alert setup">
              <Icon name="issue" />
              <span>
                {!health
                  ? 'API 연결을 확인해 주세요.'
                  : '검사하려면 스캐너와 .env의 AI 키·모델 설정이 필요합니다. 설정 후 준비 상태를 다시 확인해 주세요.'}
              </span>
              <button className="text-button" onClick={refresh}>
                다시 확인
              </button>
            </div>
          )}
          {projectId ? (
            project ? (
              <ProjectDetail
                key={project.id}
                project={project}
                ready={ready}
                running={running}
                refresh={refresh}
                onDeleted={() => {
                  go('/projects')
                  refresh()
                  setToast('프로젝트를 삭제했습니다.')
                }}
              />
            ) : (
              loaded && (
                <Empty title="프로젝트를 찾을 수 없습니다">
                  <RouteLink to="/projects">프로젝트 목록으로</RouteLink>
                </Empty>
              )
            )
          ) : page === 'reports' ? (
            <Reports />
          ) : page === 'issues' ? (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">ISSUES</p>
                  <h1>이슈</h1>
                  <p>각 프로젝트의 최근 검사에서 발견한 후보를 확인하세요.</p>
                </div>
              </div>
              <div className="alert neutral">
                <Icon name="shield" />
                <span>
                  검사가 완료된 범위의 후보입니다. 미검사·실패·중단된 프로젝트의 안전성을 의미하지
                  않습니다.
                </span>
              </div>
              {issueLoading ? (
                <Empty title="이슈를 불러오는 중입니다" />
              ) : (
                <Findings
                  findings={allFindings}
                  onProject={(value) => go('/projects/' + value.id)}
                />
              )}
            </>
          ) : (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">
                    {page === 'overview' ? 'SECURITY OVERVIEW' : 'PROJECTS'}
                  </p>
                  <h1>{page === 'overview' ? '보안 현황' : '프로젝트'}</h1>
                  <p>
                    {page === 'overview'
                      ? '워크스페이스의 검사 현황과 발견 후보를 한눈에 확인하세요.'
                      : '검사할 코드를 프로젝트로 관리하고, 보안 이슈를 확인하세요.'}
                  </p>
                </div>
                <button className="primary" onClick={() => setCreating(true)}>
                  <Icon name="plus" size={17} />
                  신규 프로젝트
                </button>
              </div>
              <div className="stats-grid">
                <Metric
                  title="전체 프로젝트"
                  value={projects.length}
                  caption={`기본 ${projects.filter((value) => value.is_default).length} · 사용자 ${projects.filter((value) => !value.is_default).length}`}
                  icon="folder"
                />
                <Metric
                  title="검사 결과 보유"
                  value={analyzed}
                  caption={`미검사·결과 없음 ${projects.length - analyzed}개`}
                  icon="shield"
                />
                <Metric
                  title="발견 후보"
                  value={findings}
                  caption="프로젝트별 최근 검사 기준"
                  icon="issue"
                />
                <Metric
                  title="검사 중"
                  value={projects.filter((value) => value.latest_scan?.status === 'RUNNING').length}
                  caption="단일 에이전트로 분석"
                  icon="clock"
                />
              </div>
              <div className="panel project-table">
                <div className="panel-heading">
                  <div className="heading-inline">
                    <h2>{page === 'overview' ? '프로젝트 현황' : '전체 프로젝트'}</h2>
                    <span className="count-pill">{projects.length}</span>
                  </div>
                  <span className="muted">프로젝트를 선택해 검사 결과를 확인하세요</span>
                </div>
                <div className="table-controls">
                  <label className="search-box">
                    <Icon name="search" size={17} />
                    <input
                      aria-label="프로젝트 검색"
                      placeholder="이름 또는 설명으로 검색"
                      value={query}
                      onChange={(event) => setQuery(event.target.value)}
                    />
                  </label>
                  <select
                    aria-label="프로젝트 유형"
                    value={filter}
                    onChange={(event) => setFilter(event.target.value)}
                  >
                    <option value="all">모든 프로젝트</option>
                    <option value="default">기본 프로젝트</option>
                    <option value="user">사용자 프로젝트</option>
                  </select>
                  <span className="result-count">{filtered.length}개 프로젝트</span>
                </div>
                {!loaded ? (
                  <Empty title="프로젝트를 불러오는 중입니다" />
                ) : filtered.length ? (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th className="project-column">프로젝트</th>
                          <th>최근 검사</th>
                          <th>발견 후보</th>
                          <th>검사 시각</th>
                          <th />
                        </tr>
                      </thead>
                      <tbody>
                        {filtered.map((value) => (
                          <tr key={value.id}>
                            <td>
                              <div className="project-cell">
                                <span className="project-icon">
                                  <Icon name={value.is_default ? 'code' : 'folder'} size={20} />
                                </span>
                                <div>
                                  <button
                                    className="project-name"
                                    onClick={() => go('/projects/' + value.id)}
                                  >
                                    {value.name}
                                  </button>
                                  <div className="project-description">
                                    {value.description || value.filename}
                                  </div>
                                  <div className="project-labels">
                                    {value.is_default ? (
                                      <span>
                                        <Icon name="lock" size={11} />
                                        기본 프로젝트
                                      </span>
                                    ) : (
                                      <span>
                                        <Icon name="upload" size={11} />
                                        사용자 업로드
                                      </span>
                                    )}
                                    <span>Java / XML</span>
                                  </div>
                                </div>
                              </div>
                            </td>
                            <td>
                              <Status value={value.latest_scan?.status} />
                            </td>
                            <td>
                              {value.latest_scan?.finding_count == null ? (
                                <span className="muted">—</span>
                              ) : (
                                <div className="issue-counts">
                                  <span>
                                    SAST <b>{value.latest_scan.sast_count}</b>
                                  </span>
                                  <span>
                                    SCA <b>{value.latest_scan.sca_count}</b>
                                  </span>
                                </div>
                              )}
                            </td>
                            <td className="muted nowrap">{date(value.latest_scan?.created_at)}</td>
                            <td>
                              <button
                                className="icon-button"
                                aria-label={value.name + ' 열기'}
                                onClick={() => go('/projects/' + value.id)}
                              >
                                <Icon name="chevron" size={17} />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <Empty title="일치하는 프로젝트가 없습니다">
                    <p>검색어나 필터를 변경해 주세요.</p>
                  </Empty>
                )}
              </div>
              <div className="footnote">
                <Icon name="lock" size={14} />
                <span>
                  기본 프로젝트 4개는 삭제할 수 없습니다. 내 코드는 ‘신규 프로젝트’에서 ZIP으로
                  등록하세요.
                </span>
              </div>
            </>
          )}
        </main>
        <footer className="app-footer">
          <span>PatchLens</span>
          <span>로컬 프로젝트 분석 · 근거 기반 검토</span>
        </footer>
      </div>
      {creating && (
        <NewProject
          onClose={closeCreate}
          onCreated={(value) => {
            setCreating(false)
            setProjects((previous) => [...previous, value])
            go('/projects/' + value.id)
            refresh()
            setToast('프로젝트를 등록했습니다. 검사 시작을 눌러 분석하세요.')
          }}
        />
      )}
      {toast && (
        <div className="toast" role="status">
          <Icon name="check" size={17} />
          {toast}
        </div>
      )}
    </div>
  )
}
function Metric({
  title,
  value,
  caption,
  icon,
}: {
  title: string
  value: number
  caption: string
  icon: string
}) {
  return (
    <div className="metric">
      <div>
        <span>{title}</span>
        <Icon name={icon} size={19} />
      </div>
      <strong>{value}</strong>
      <small>{caption}</small>
    </div>
  )
}
