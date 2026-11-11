import { useState } from 'react'
import { text, type Project, type Report, type Row } from './api'
import { Empty, Icon, Status } from './ui'
import { findingHelp, remediationLabels, reviewStatus } from './findingHelp'
import SourceExcerpt from './SourceExcerpt'

export function Findings({
  findings,
  reviews = [],
  onFile,
  onProject,
  scanId,
}: {
  findings: Row[]
  reviews?: Row[]
  onFile?: (path: string, start?: number, end?: number) => void
  onProject?: (project: Project) => void
  scanId?: string
}) {
  const [query, setQuery] = useState(''),
    [kind, setKind] = useState('all'),
    [open, setOpen] = useState<string | null>(null)
  const filtered = findings.filter(
    (value) =>
      (kind === 'all' || value.kind === kind) &&
      (JSON.stringify(value) + findingHelp(value).title)
        .toLowerCase()
        .includes(query.toLowerCase()),
  )
  return (
    <div className="panel findings">
      <details className="result-guide">
        <summary>검사 결과는 어떻게 읽나요?</summary>
        <p>
          <strong>검사 규칙</strong>은 도구가 의심스러운 코드를 찾을 때 사용하는 패턴입니다. 규칙
          일치만으로 실제 취약점이 확정되지는 않습니다.
        </p>
        <p>
          <strong>CWE</strong>는 취약점 종류를 구분하는 공통 번호입니다. 예를 들어 CWE-89는 SQL
          명령에 외부 입력이 섞이는 문제를 뜻하며, 위험도 점수나 발견 개수가 아닙니다.
        </p>
        <p>
          <strong>검토 상태</strong>는 코드 패턴이 발견됐는지, 보안 공지와 버전이 일치하는지
          나타냅니다. AI 검토가 있어도 실제 입력 흐름과 설정은 담당자가 확인해야 합니다.
        </p>
      </details>
      <div className="table-controls">
        <label className="search-box">
          <Icon name="search" size={17} />
          <input
            aria-label="이슈 검색"
            placeholder="문제 설명, 파일, 패키지로 검색"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <select
          aria-label="이슈 유형"
          value={kind}
          onChange={(event) => setKind(event.target.value)}
        >
          <option value="all">모든 검사 유형</option>
          <option value="SAST">코드 분석 · SAST</option>
          <option value="SCA">의존성 분석 · SCA</option>
        </select>
        <span className="result-count">{filtered.length}개 후보</span>
      </div>
      {filtered.length ? (
        filtered.map((finding, index) => {
          const project = finding.project as Project | undefined
          const id = text(finding.id, String(index)) + (project?.id ?? '')
          const review = reviews.find((value) => value.finding_id === finding.id)
          const help = findingHelp(finding),
            status = reviewStatus(finding.review_status)
          const contextScanId =
            scanId ?? (typeof finding.scan_id === 'string' ? finding.scan_id : undefined)
          return (
            <article className="finding" key={id}>
              <div className="finding-heading">
                <span className={'finding-icon ' + (finding.kind === 'SCA' ? 'sca' : '')}>
                  <Icon name={finding.kind === 'SCA' ? 'folder' : 'code'} size={19} />
                </span>
                <div className="finding-main">
                  <div className="finding-title">
                    <button
                      onClick={() => setOpen(open === id ? null : id)}
                      aria-expanded={open === id}
                    >
                      {help.title}
                    </button>
                    <span className="badge subtle">
                      {finding.kind === 'SCA' ? '라이브러리 검사' : '코드 검사'}
                    </span>
                    {help.cwe && (
                      <span className="badge cwe" title="취약점 종류의 공통 분류 번호">
                        {help.cwe}
                      </span>
                    )}
                  </div>
                  <div className="finding-location">
                    {project && onProject && (
                      <button className="text-button" onClick={() => onProject(project)}>
                        {project.name}
                      </button>
                    )}
                    {onFile && finding.file ? (
                      <button
                        className="text-button"
                        onClick={() =>
                          onFile(
                            String(finding.file),
                            Number(finding.start_line) || undefined,
                            Number(finding.end_line) || undefined,
                          )
                        }
                      >
                        {text(finding.file)}
                        {finding.start_line ? ' · ' + text(finding.start_line) + '행' : ''}
                      </button>
                    ) : (
                      <span>{text(finding.file ?? finding.package)}</span>
                    )}
                  </div>
                </div>
                <span className="candidate-label" title={status.detail}>
                  {status.label}
                </span>
                <button
                  className="icon-button"
                  aria-label="문제 설명과 코드 보기"
                  onClick={() => setOpen(open === id ? null : id)}
                  aria-expanded={open === id}
                >
                  <Icon name={open === id ? 'close' : 'chevron'} size={17} />
                </button>
              </div>
              <p className="finding-plain-summary">{help.problem}</p>
              {open === id && (
                <div className="finding-body">
                  <div className="finding-explanation">
                    <section>
                      <h4>어떤 문제가 생길 수 있나요?</h4>
                      <p>{help.impact}</p>
                    </section>
                    <section>
                      <h4>왜 이 항목이 표시됐나요?</h4>
                      <p>{help.reason}</p>
                    </section>
                    <section>
                      <h4>어떻게 조치하면 되나요?</h4>
                      <ol>
                        {help.steps.map((step) => (
                          <li key={step}>{step}</li>
                        ))}
                      </ol>
                    </section>
                  </div>
                  <SourceExcerpt
                    key={id + contextScanId}
                    finding={finding}
                    scanId={contextScanId}
                    onFile={onFile}
                  />
                  <div className="finding-verdict">
                    <h4>현재 판단: {status.label}</h4>
                    <p>{status.detail}</p>
                  </div>
                  {review && (
                    <div className="review-note">
                      <h4>AI가 제안한 수정 방향</h4>
                      <p>
                        {remediationLabels[String(review.remediation)] ??
                          '구체적인 수정 방향이 확인되지 않았습니다. 담당자 검토가 필요합니다.'}
                      </p>
                      <p className="muted">
                        AI의 제안은 수정 완료나 취약점 확정을 의미하지 않습니다.
                      </p>
                    </div>
                  )}
                  <details className="technical-details">
                    <summary>탐지 규칙 · CWE · 검토 상태 자세히 보기</summary>
                    <dl>
                      <div>
                        <dt>검사 규칙</dt>
                        <dd>
                          <code>
                            {text(
                              finding.rule,
                              finding.kind === 'SCA'
                                ? '패키지·버전의 보안 공지 매칭'
                                : '규칙 정보 없음',
                            )}
                          </code>
                          <p>검사 도구가 코드를 찾아낸 패턴의 이름입니다.</p>
                        </dd>
                      </div>
                      <div>
                        <dt>취약점 종류 (CWE)</dt>
                        <dd>
                          {help.cwe ? (
                            <a
                              href={
                                'https://cwe.mitre.org/data/definitions/' +
                                help.cwe.replace('CWE-', '') +
                                '.html'
                              }
                              target="_blank"
                              rel="noreferrer"
                            >
                              {help.cwe} · 공식 분류 설명 ↗
                            </a>
                          ) : (
                            '이 결과에는 CWE 분류가 없습니다.'
                          )}
                          <p>CWE는 문제 종류를 구분하는 번호이며 위험도 점수가 아닙니다.</p>
                        </dd>
                      </div>
                      <div>
                        <dt>검토 상태</dt>
                        <dd>
                          {status.label} <code>({text(finding.review_status)})</code>
                          <p>{status.detail}</p>
                        </dd>
                      </div>
                      {!!finding.package && (
                        <div>
                          <dt>라이브러리</dt>
                          <dd>
                            {text(finding.package)} · {text(finding.version)}
                          </dd>
                        </div>
                      )}
                      {Array.isArray(finding.advisory_ids) && (
                        <div>
                          <dt>보안 공지</dt>
                          <dd>
                            {finding.advisory_ids.map((value) => {
                              const advisoryId = String(value)
                              const url = advisoryId.startsWith('CVE-')
                                ? 'https://www.cve.org/CVERecord?id=' +
                                  encodeURIComponent(advisoryId)
                                : advisoryId.startsWith('GHSA-')
                                  ? 'https://github.com/advisories/' +
                                    encodeURIComponent(advisoryId)
                                  : null
                              return (
                                <p key={advisoryId}>
                                  {url ? (
                                    <a href={url} target="_blank" rel="noreferrer">
                                      {advisoryId} ↗
                                    </a>
                                  ) : (
                                    advisoryId
                                  )}
                                </p>
                              )
                            })}
                          </dd>
                        </div>
                      )}
                    </dl>
                  </details>
                  <details>
                    <summary>검사 근거 식별자 · 개발자용</summary>
                    <pre>{JSON.stringify(finding.evidence_refs ?? [], null, 2)}</pre>
                  </details>
                </div>
              )}
            </article>
          )
        })
      ) : (
        <Empty title={findings.length ? '검색 결과가 없습니다' : '표시할 발견 후보가 없습니다'}>
          <p>
            {findings.length
              ? '검색어나 검사 유형을 변경해 주세요.'
              : '검사 상태와 분석 한계를 함께 확인하세요. 후보가 없다는 사실만으로 안전성을 보장하지 않습니다.'}
          </p>
        </Empty>
      )}
    </div>
  )
}
export function ReportDetails({ report }: { report: Report }) {
  return (
    <div className="panel report-details">
      <div className="panel-heading">
        <h2>검사 실행 정보</h2>
      </div>
      <div className="usage-grid">
        <div>
          <small>분석 시간</small>
          <strong>{(report.usage.latency_ms / 1000).toFixed(1)}초</strong>
        </div>
        <div>
          <small>AI 호출</small>
          <strong>{report.usage.model_calls}회</strong>
        </div>
        <div>
          <small>토큰 · 입력 / 출력</small>
          <strong>
            {report.usage.input_tokens.toLocaleString()} /{' '}
            {report.usage.output_tokens.toLocaleString()}
          </strong>
        </div>
        <div>
          <small>모델 비용</small>
          <strong>
            {report.usage.cost_usd == null ? '미확정' : '$' + report.usage.cost_usd.toFixed(4)}
          </strong>
        </div>
      </div>
      {report.coverage && (
        <div className="panel-body">
          <p>발견된 언어: {report.project_profile?.language_hints.join(' · ') || '언어 미확인'}</p>
          <p>코드 검사: <Status value={report.coverage.run_semgrep} /> · 의존성 검사: <Status value={report.coverage.run_osv_scanner} /></p>
          {!!report.project_profile?.unsupported_sast_files.length && (
            <p>검사 미지원 소스: {report.project_profile.unsupported_sast_files.join(' · ')}</p>
          )}
          {!!report.project_profile?.unsupported_dependency_files.length && (
            <p>검사 미지원 의존성 파일: {report.project_profile.unsupported_dependency_files.join(' · ')}</p>
          )}
        </div>
      )}
      {!!report.scanner_runs?.length && (
        <details>
          <summary>사용한 검사 도구 · 규칙 · 공지 데이터</summary>
          {report.scanner_runs.map((run, index) => (
            <div key={index} className="panel-body">
              <p><strong>{run.tool}</strong> · <Status value={run.status} /></p>
              {run.rule_sets && <p>규칙 묶음: {run.rule_sets.join(' · ')} · {run.rule_count}개 규칙</p>}
              {run.rules_sha256 && <p className="muted">규칙 SHA-256: {run.rules_sha256}</p>}
              {run.scanned_files && <p>도구가 확인한 파일: {run.scanned_files.length}개</p>}
              {run.package_count != null && <p>확인한 패키지: {run.package_count}개 · {run.offline ? '오프라인 공지 대조' : '도구 결과'}</p>}
              {run.databases && Object.entries(run.databases).map(([name, db]) => (
                <p key={name} className="muted">{name} 공지 데이터: {db.downloaded_at ?? db.snapshot_id ?? '시점 미확인'}</p>
              ))}
            </div>
          ))}
        </details>
      )}
      <details>
        <summary>에이전트 실행 기록 · TRACE</summary>
        <p className="muted">종료 사유: {report.stop_reason}</p>
        <pre>{JSON.stringify(report.trace, null, 2)}</pre>
      </details>
    </div>
  )
}
