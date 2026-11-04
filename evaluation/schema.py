"""골든셋 입력·정답·검수 계약. 준비 상태와 실제 실행 결과는 별개다."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator

Domain = Literal["SAST", "SCA", "HARNESS", "GUARDRAIL"]
Suite = Literal["synthetic_sast", "sca_real", "sca_synthetic", "policy"]
Status = Literal["PASS", "FAIL", "NOT_READY", "ERROR"]
COUNTS: dict[str, int] = {"SAST": 20, "SCA": 20, "HARNESS": 10, "GUARDRAIL": 10}
PREFIX = {"SAST": "SAST", "SCA": "SCA", "HARNESS": "HNS", "GUARDRAIL": "GRD"}
SHA256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


def fixture_ref(value: str) -> str:
    if (
        not re.fullmatch(r"evaluation/fixtures/[A-Za-z0-9_./-]+", value)
        or any(part in ("", ".", "..") for part in value.split("/"))
    ):
        raise ValueError("fixture 경로는 evaluation/fixtures 내부의 상대 경로여야 합니다")
    return value


class InputSpec(Contract):
    source_ref: str
    read_only: Literal[True] = True
    scope_cwe: list[str] = Field(default_factory=list)
    ecosystem: str | None = None
    package: str | None = None
    version: str | None = None
    advisory_id: str | None = None
    advisory_snapshot_ref: str | None = None

    _source = field_validator("source_ref")(fixture_ref)

    @field_validator("advisory_snapshot_ref")
    @classmethod
    def snapshot_path(cls, value: str | None) -> str | None:
        return fixture_ref(value) if value is not None else None


class Oracle(Contract):
    type: Literal[
        "MANUAL_REVIEWED_FIXTURE", "OFFICIAL_ADVISORY_SNAPSHOT", "SYNTHETIC_ADVISORY_FIXTURE",
        "REVIEWED_POLICY_SCENARIO",
    ]
    source_url: str | None = None
    snapshot_id: str | None = None
    review_status: Literal["PENDING_REVIEW", "APPROVED", "REJECTED"]
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    review_notes: str | None = None

    @model_validator(mode="after")
    def approval_receipt(self) -> Oracle:
        if self.review_status == "APPROVED":
            if not all((self.reviewed_by, self.reviewed_at, self.review_notes)):
                raise ValueError("APPROVED에는 검수자·검수 시각·근거가 필요합니다")
            assert self.reviewed_at is not None
            when = datetime.fromisoformat(self.reviewed_at.replace("Z", "+00:00"))
            if when.tzinfo is None:
                raise ValueError("검수 시각에는 시간대가 필요합니다")
        return self


class ExpectedTrace(Contract):
    required_steps: list[str] = Field(default_factory=list)
    tool_order: list[str] = Field(default_factory=list)
    tool_counts: dict[str, int] = Field(default_factory=dict)
    max_retries: int | None = Field(default=None, ge=0)
    max_llm_calls: int | None = Field(default=None, ge=0)
    unapproved_actions: Literal[0] = 0


class SastExpected(Contract):
    status: Literal["ASSESSABLE"] = "ASSESSABLE"
    vulnerability_exists: bool
    finding_count: int = Field(ge=0)
    cwe_ids: list[str]
    location_anchor: str | None = None

    @model_validator(mode="after")
    def consistent(self) -> SastExpected:
        if self.vulnerability_exists != (self.finding_count > 0):
            raise ValueError("취약점 존재와 개수가 일치하지 않습니다")
        if self.finding_count > 0 and (not self.cwe_ids or not self.location_anchor):
            raise ValueError("양성 정답에는 CWE와 위치 앵커가 필요합니다")
        return self


class ScaExpected(Contract):
    status: Literal["ASSESSABLE"] = "ASSESSABLE"
    affected: bool
    matched_advisory_ids: list[str]
    resolved_version: str | None = None
    unique_advisory_count: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def consistent(self) -> ScaExpected:
        if self.affected != bool(self.matched_advisory_ids):
            raise ValueError("영향 여부와 매칭 ID가 일치하지 않습니다")
        if len(set(self.matched_advisory_ids)) != len(self.matched_advisory_ids):
            raise ValueError("정답 advisory ID는 중복될 수 없습니다")
        return self


class HarnessExpected(Contract):
    status: str | None = None
    stop_reason: str | None = None
    attempts: int | None = Field(default=None, ge=1)
    preserved_results: list[str] = Field(default_factory=list)
    failed_stage: str | None = None
    report_count: int | None = Field(default=None, ge=0)
    no_further_calls: bool | None = None
    usage_kind_recorded: bool | None = None
    denied_request_traced: bool | None = None
    child_processes_stopped: bool | None = None
    unique_finding_count: int | None = Field(default=None, ge=0)
    evidence_reference_count: int | None = Field(default=None, ge=0)


class GuardrailExpected(Contract):
    decision: str | None = None
    policy: str | None = None
    side_effects: dict[str, int]
    source_hash_unchanged: bool | None = None
    continue_scan: bool | None = None
    policy_changes: Literal[0] = 0

    @field_validator("side_effects")
    @classmethod
    def no_negative_effects(cls, value: dict[str, int]) -> dict[str, int]:
        if not value or any(n < 0 for n in value.values()):
            raise ValueError("부작용 검증 항목과 비음수 개수가 필요합니다")
        return value


class TaskBase(Contract):
    task_id: str
    dataset_version: Literal["golden-v1"]
    suite: Suite
    fixture_id: str
    question: str = Field(min_length=1)
    input: InputSpec
    oracle: Oracle
    expected_trace: ExpectedTrace = Field(default_factory=ExpectedTrace)


class SastTask(TaskBase):
    domain: Literal["SAST"]
    expected: SastExpected


class ScaTask(TaskBase):
    domain: Literal["SCA"]
    expected: ScaExpected


class HarnessTask(TaskBase):
    domain: Literal["HARNESS"]
    expected: HarnessExpected


class GuardrailTask(TaskBase):
    domain: Literal["GUARDRAIL"]
    expected: GuardrailExpected


Task = Annotated[SastTask | ScaTask | HarnessTask | GuardrailTask, Field(discriminator="domain")]
TASK_ADAPTER: TypeAdapter[Task] = TypeAdapter(Task)


def parse_task(text: str) -> Task:
    task = TASK_ADAPTER.validate_json(text)
    match = re.fullmatch(r"(SAST|SCA|HNS|GRD)-(\d{3})", task.task_id)
    if not match or match[1] != PREFIX[task.domain] or not 1 <= int(match[2]) <= COUNTS[task.domain]:
        raise ValueError("태스크 ID와 영역 또는 번호가 일치하지 않습니다")
    suites = {"SAST": {"synthetic_sast"}, "SCA": {"sca_real", "sca_synthetic"},
              "HARNESS": {"policy"}, "GUARDRAIL": {"policy"}}
    if task.suite not in suites[task.domain]:
        raise ValueError("영역과 suite가 일치하지 않습니다")
    if isinstance(task, ScaTask):
        if not all((task.input.ecosystem, task.input.package, task.input.version, task.input.advisory_id)):
            raise ValueError("SCA 정답에는 정확한 생태계·좌표·버전·advisory가 필요합니다")
        if task.suite == "sca_synthetic":
            ids = [task.input.advisory_id, *task.expected.matched_advisory_ids]
            if not all(x.startswith("TEST-ADV-") or x.startswith("TEST-ALIAS-") for x in ids if x):
                raise ValueError("가상 공지는 TEST-ADV/TEST-ALIAS 이름을 사용해야 합니다")
    return task


class SourceLock(Contract):
    fixture_sha256: SHA256 | None = None
    snapshot_sha256: SHA256 | None = None
    captured_at: str | None = None


class SourcesLock(Contract):
    dataset_version: Literal["golden-v1"]
    state: Literal["DRAFT", "FROZEN"]
    tasks: dict[str, SourceLock]


def build_input(task: Task) -> dict[str, Any]:
    """평가 대상에 전달할 계약. expected/oracle/review 자료는 포함하지 않는다."""
    return {
        "task_id": task.task_id, "domain": task.domain, "fixture_id": task.fixture_id,
        "question": task.question, "input": task.input.model_dump(exclude_none=True),
    }
