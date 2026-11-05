import { useEffect, useState } from 'react'
import { api, text, type Evaluation, type Row } from './api'
import { Empty, Status } from './ui'
export default function Reports() {
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null),
    [baseline, setBaseline] = useState<Row | null>(null),
    [error, setError] = useState('')
  useEffect(() => {
    let active = true
    Promise.all([api<Evaluation>('/evaluation'), api<Row>('/demo/baseline')])
      .then(([a, b]) => {
        if (active) {
          setEvaluation(a)
          setBaseline(b)
        }
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
    return () => {
      active = false
    }
  }, [])
  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">VALIDATION</p>
          <h1>평가 · 시연</h1>
          <p>고정 태스크 평가와 사전 시연 기록을 확인합니다.</p>
        </div>
      </div>
      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}
      <div className="panel">
        <div className="panel-heading">
          <h2>60개 고정 태스크 평가</h2>
          <span className="badge subtle">개발·실험용</span>
        </div>
        <div className="panel-body">
          <p className="muted">
            SAST 20 · SCA 20 · 하네스 10 · 가드레일 10. 실제 저장된 단일 에이전트 평가 결과입니다.
          </p>
          {evaluation?.counts ? (
            <>
              <div className="evaluation-counts">
                {Object.entries(evaluation.counts).map(([key, value]) => (
                  <div key={key}>
                    <Status value={key} />
                    <strong>{value}</strong>
                  </div>
                ))}
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>태스크</th>
                      <th>상태</th>
                      <th>결과 통과</th>
                      <th>실행 궤적 통과</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evaluation.tasks?.map((value) => (
                      <tr key={value.task_id}>
                        <td>{value.task_id}</td>
                        <td>
                          <Status value={value.status} />
                        </td>
                        <td>
                          {value.result_pass === null
                            ? '미평가'
                            : value.result_pass
                              ? '통과'
                              : '실패'}
                        </td>
                        <td>
                          {value.trajectory_pass === null
                            ? '미평가'
                            : value.trajectory_pass
                              ? '통과'
                              : '실패'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <Empty title="평가 보고서가 아직 준비되지 않았습니다">
              <p>개발 문서의 평가 안내에 따라 보고서를 생성해 주세요.</p>
            </Empty>
          )}
        </div>
      </div>
      <div className="panel baseline">
        <div className="panel-heading">
          <h2>사전 시연 기록</h2>
          <span className="badge subtle">현재 검사와 별도 기록</span>
        </div>
        {baseline?.run_id ? (
          <div className="panel-body">
            <p>실행 ID: {text(baseline.run_id)}</p>
            <details>
              <summary>저장된 시연 기록 보기</summary>
              <pre>{JSON.stringify(baseline, null, 2)}</pre>
            </details>
          </div>
        ) : (
          <Empty title="사전 시연 기록이 없습니다">
            <p>고정된 시연 기록이 생성되면 이곳에 표시됩니다.</p>
          </Empty>
        )}
      </div>
    </>
  )
}
