import { useState } from 'react'
import { api, encodeZip, type Project } from './api'
import { Icon, Modal } from './ui'

export function NewProject({
  onClose,
  onCreated,
}: {
  onClose: () => void
  onCreated: (value: Project) => void
}) {
  const [name, setName] = useState(''),
    [description, setDescription] = useState('')
  const [file, setFile] = useState<File | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  async function submit() {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      onCreated(
        await api<Project>('/projects', {
          name: name.trim(),
          description: description.trim(),
          filename: file.name,
          zip_base64: await encodeZip(file),
        }),
      )
    } catch (cause) {
      setError((cause as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal title="신규 프로젝트" onClose={onClose}>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          void submit()
        }}
      >
        <div className="modal-body">
          <p className="modal-intro">분석할 코드를 등록해 프로젝트별로 검사 결과를 관리하세요.</p>
          <label className="field">
            프로젝트 이름 <span>*</span>
            <input
              required
              maxLength={100}
              placeholder="예: 결제 서비스"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
          <label className="field">
            설명 <small>선택</small>
            <textarea
              maxLength={500}
              placeholder="프로젝트에 대한 간단한 설명"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </label>
          <label className="upload-zone">
            <Icon name="upload" size={28} />
            <strong>{file?.name ?? '소스 ZIP 파일 선택'}</strong>
            <span>
              {file
                ? (file.size / 1024).toFixed(1) + ' KB · 다른 파일을 선택하려면 클릭'
                : '8MB 이하 · 최대 200개 파일'}
            </span>
            <input
              required
              type="file"
              aria-label="소스 ZIP 파일"
              accept=".zip"
              onChange={(event) => {
                const value = event.target.files?.[0] ?? null
                setFile(value)
                if (!name && value) setName(value.name.replace(/\.zip$/i, ''))
                setError('')
              }}
            />
          </label>
          <p className="field-help">
            Java / XML 소스를 포함한 ZIP을 올려 주세요. MD·TXT·JSON 파일도 함께 포함할 수 있습니다.
            코드는 이 PC에 저장되며, 등록 후 검사를 시작할 수 있습니다.
          </p>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
        <div className="modal-footer">
          <button type="button" onClick={onClose} disabled={busy}>
            취소
          </button>
          <button className="primary" disabled={!file || !name.trim() || busy}>
            {busy ? '등록 중…' : '프로젝트 등록'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

export function ScanConsent({
  name,
  busy,
  onClose,
  onStart,
}: {
  name: string
  busy: boolean
  onClose: () => void
  onStart: () => void
}) {
  const [consent, setConsent] = useState(false)
  return (
    <Modal title="프로젝트 검사" onClose={onClose}>
      <div className="modal-body">
        <p>
          <strong>{name}</strong>의 코드와 직접 의존성을 분석합니다.
        </p>
        <div className="pipeline-steps">
          계획 수립 <Icon name="chevron" size={13} /> 코드·의존성 검사{' '}
          <Icon name="chevron" size={13} /> AI 검토
        </div>
        <p className="field-help">
          AI 검토를 위해 파일 경로·줄 번호·취약점 유형·패키지 정보 등 검사 결과를 OpenAI API로
          전송합니다. 소스 본문과 ZIP 전체는 AI 입력에 포함하지 않습니다. 실제 모델 사용 비용이
          발생할 수 있습니다.
        </p>
        <label className="check-field">
          <input
            type="checkbox"
            checked={consent}
            onChange={(event) => setConsent(event.target.checked)}
          />
          이 프로젝트의 검사 결과 정보를 OpenAI에 보내 검토받는 데 동의합니다.
        </label>
      </div>
      <div className="modal-footer">
        <button onClick={onClose} disabled={busy}>
          취소
        </button>
        <button className="primary" disabled={!consent || busy} onClick={onStart}>
          {busy ? '시작 중…' : '동의하고 검사 시작'}
        </button>
      </div>
    </Modal>
  )
}
