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
            UTF-8 텍스트 소스·lock 파일·SBOM을 포함한 프로젝트 ZIP을 올려 주세요.
            의존성 파일만 있는 프로젝트도 등록할 수 있습니다. 검사 미지원 파일은 보고서에 표시됩니다.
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
          <strong>{name}</strong>의 코드와 확인 가능한 의존성을 분석합니다.
        </p>
        <div className="pipeline-steps">
          프로젝트 파악 <Icon name="chevron" size={13} /> AI 도구 선택·검사·재판단{' '}
          <Icon name="chevron" size={13} /> 근거 검토
        </div>
        <p className="field-help">
          프로젝트의 파일 목록·언어·의존성 정보와 검사 결과를 OpenAI API로 전송합니다.
          AI가 추가 확인을 요청하면 소스 또는 의존성 파일의 최소 발췌(한 번에 최대 40줄)를
          전송할 수 있습니다. 시크릿이 포함된 프로젝트는 업로드 전에 제거해 주세요.
          실제 모델 사용 비용이 발생할 수 있습니다.
        </p>
        <label className="check-field">
          <input
            type="checkbox"
            checked={consent}
            onChange={(event) => setConsent(event.target.checked)}
          />
          프로젝트 정보·검사 결과·필요한 최소 소스 발췌를 OpenAI에 보내는 데 동의합니다.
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
