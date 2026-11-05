"""Semgrep는 제한된 컨테이너에서만 실행. Maven은 XML을 읽고 빌드하지 않는다."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from app.runtime import Runtime, ToolFailure
from app.safety import checked_tree
from app.scanner_input import scanner_input

IMAGE = "semgrep/semgrep:1.183.0"
RULES = Path(__file__).resolve().parents[2] / "scanner" / "rules.json"


def semgrep(root: Path, runtime: Runtime) -> list[dict[str, Any]]:
    runtime.check()
    with scanner_input(root, RULES) as (mounts, config, scan_path):
        runtime.check()
        return _semgrep(runtime, mounts, config, scan_path)


def _semgrep(
    runtime: Runtime, mounts: list[str], config: str, scan_path: str,
) -> list[dict[str, Any]]:
    name = "patchlens-" + uuid.uuid4().hex
    # 고정 argv만 사용하며 분석 대상의 빌드나 테스트를 실행하지 않는다.
    args = ["docker", "run", "--rm", "--pull=never", "--platform=linux/amd64", "--name", name,
            "--network=none", "--read-only", "--user=1000:1000", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--pids-limit=64", "--memory=768m", "--cpus=1",
            "--tmpfs=/tmp:rw,nosuid,noexec,size=128m,uid=1000,gid=1000,mode=1777",
            "-e", "HOME=/tmp", "-e", "SEMGREP_SEND_METRICS=off",
            *mounts,
            "--workdir=/tmp", "--entrypoint=semgrep", IMAGE, "scan", "--oss-only",
            f"--config={config}", "--json", "--metrics=off", "--disable-version-check",
            "--no-git-ignore", "--jobs=1", "--timeout=5", "--max-memory=256", scan_path]
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        process = subprocess.Popen(args, stdout=stdout, stderr=stderr)
        try:
            while process.poll() is None:
                runtime.check()
                if stdout.tell() > 16 * 1024 * 1024 or stderr.tell() > 1024 * 1024:
                    raise ToolFailure("SCANNER_OUTPUT_LIMIT")
                time.sleep(0.05)
            if process.returncode != 0:
                raise ToolFailure("SCANNER_FAILED")
            stdout.seek(0)
            raw = json.load(stdout)
            if raw.get("errors"):
                raise ToolFailure("SCANNER_INCOMPLETE")
        finally:
            if process.poll() is None:
                # CLI를 먼저 정지시켜 추가 생성/시작을 막고 컨테이너도 제거한다.
                process.kill()
                process.wait(timeout=5)
                cleanup = subprocess.run(["docker", "rm", "-f", name], capture_output=True,
                                         timeout=10, check=False)
                runtime.emit("scanner_cleanup", removed=cleanup.returncode == 0)
            process.wait(timeout=10)
    findings = []
    for match in raw.get("results", []):
        path = str(match["path"]).removeprefix(scan_path + "/")
        if path.startswith("/") or ".." in Path(path).parts:
            raise ToolFailure("SCANNER_PATH")
        metadata = match["extra"].get("metadata", {})
        rule = match["check_id"].split(".")[-1]
        start, end = match["start"]["line"], match["end"]["line"]
        identity = hashlib.sha256(f"{path}:{start}:{end}:{rule}".encode()).hexdigest()[:20]
        findings.append({"id": identity, "kind": "SAST", "file": path,
                         "start_line": start, "end_line": end, "rule": rule,
                         "cwe": metadata.get("cwe", ""), "review_status": "CANDIDATE",
                         "evidence_refs": [f"semgrep:{path}:{start}:{rule}"]})
    return findings


def maven(root: Path) -> list[dict[str, Any]]:
    dependencies = []
    for path in checked_tree(root):
        if path.name != "pom.xml":
            continue
        data = path.read_bytes()
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            raise ValueError("XML_ENTITY")
        tree = ET.fromstring(data)
        for node in tree.iter():
            node.tag = node.tag.split("}")[-1]
        properties = {p.tag: p.text or "" for p in tree.findall("./properties/*")}
        # 직접 의존성만. plugin/dependencyManagement는 실제 의존성으로 간주하지 않는다.
        for dep in tree.findall("./dependencies/dependency"):
            group, artifact = dep.findtext("groupId"), dep.findtext("artifactId")
            value = dep.findtext("version")
            if not group or not artifact:
                continue
            if value and re.fullmatch(r"\$\{[^}]+\}", value):
                value = properties.get(value[2:-1])
            exact = bool(value and re.fullmatch(r"\d+(?:\.\d+){1,3}", value))
            dependencies.append({"ecosystem": "Maven", "package": f"{group}:{artifact}",
                                 "version": value if exact else None,
                                 "status": "RESOLVED" if exact else "UNRESOLVED_VERSION",
                                 "file": path.relative_to(root).as_posix()})
    return dependencies


def version_key(value: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+(?:\.\d+){0,3}", value):
        raise ValueError("UNSUPPORTED_VERSION_ORDER")
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (4 - len(parts))


def affected_by(version: str, affected: dict[str, Any]) -> bool:
    if version in affected.get("versions", []):
        return True
    key = version_key(version)
    for item in affected.get("ranges", []):
        active = False
        for event in item.get("events", []):
            if "introduced" in event:
                introduced = event["introduced"]
                # Maven pre-release 정렬은 이 최소 버전에서 미지원.
                if introduced == "0":
                    active = True
                else:
                    try:
                        active = key >= version_key(introduced)
                    except ValueError:
                        active = False
            elif "fixed" in event:
                if active and key < version_key(event["fixed"]):
                    return True
                active = False
            elif "last_affected" in event:
                if active and key <= version_key(event["last_affected"]):
                    return True
                active = False
        if active:
            return True
    return False


def snapshot_lookup(
    dependency: dict[str, Any], snapshot: dict[str, Any], query_id: str | None = None,
) -> list[dict[str, Any]]:
    if dependency["status"] != "RESOLVED":
        return []
    hits: dict[str, dict[str, Any]] = {}
    for advisory in snapshot["advisories"]:
        ids = [advisory["id"], *advisory.get("aliases", [])]
        if query_id and query_id not in ids:
            continue
        for item in advisory["affected"]:
            package = item["package"]
            if (package["ecosystem"] == dependency["ecosystem"]
                    and package["name"] == dependency["package"]
                    and affected_by(dependency["version"], item)):
                canonical = next((v for v in ids if v.startswith(("CVE-", "TEST-ADV-"))), ids[0])
                hits[canonical] = {"id": canonical, "aliases": ids,
                                   "evidence": snapshot["snapshot_id"]}
    return list(hits.values())


def osv_query(dependency: dict[str, Any], timeout: float) -> dict[str, Any]:
    if dependency["status"] != "RESOLVED":
        raise ValueError("UNRESOLVED_VERSION")
    if dependency["package"].startswith("org.vulnguard.fixture:"):
        raise ValueError("SYNTHETIC_EXTERNAL_QUERY_FORBIDDEN")
    with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        response = client.post("https://api.osv.dev/v1/query",
                               json={"package": {"ecosystem": "Maven", "name": dependency["package"]},
                                     "version": dependency["version"]})
        response.raise_for_status()
        if len(response.content) > 2 * 1024 * 1024:
            raise ValueError("OSV_OUTPUT_LIMIT")
        value: dict[str, Any] = response.json()
        if value.get("next_page_token"):
            raise ValueError("OSV_PAGINATION_UNSUPPORTED")
        return value


def sca(
    dependencies: list[dict[str, Any]], runtime: Runtime,
    snapshot: dict[str, Any] | None = None,
    query: Callable[[dict[str, Any], float], dict[str, Any]] = osv_query,
) -> list[dict[str, Any]]:
    findings = []
    for dep in dependencies:
        if dep["status"] != "RESOLVED":
            continue
        if snapshot is not None:
            # 혼합 스냅샷의 음성 대조군도 TEST 공지 조회로 기록한다.
            official_package = any(
                not item["id"].startswith("TEST-ADV-")
                and any(row["package"]["ecosystem"] == dep["ecosystem"]
                        and row["package"]["name"] == dep["package"]
                        for row in item["affected"])
                for item in snapshot["advisories"])
            has_test_data = any(item["id"].startswith("TEST-ADV-")
                                for item in snapshot["advisories"])
            tool = ("advisory.mock_lookup" if has_test_data and not official_package
                    else "osv.snapshot_lookup")
            hits = runtime.call(tool, lambda: snapshot_lookup(dep, snapshot), stage="S05")
        else:
            raw = runtime.retry("osv.query", lambda: query(dep, min(10, runtime.remaining())),
                                stage="S05")
            hits = [{"id": v["id"], "evidence": v["id"]} for v in raw.get("vulns", [])]
        for hit in hits:
            identity = hashlib.sha256(f"{dep['package']}:{dep['version']}:{hit['id']}".encode()).hexdigest()[:20]
            findings.append({"id": identity, "kind": "SCA", "package": dep["package"],
                             "version": dep["version"], "advisory_ids": [hit["id"]],
                             "file": dep["file"], "review_status": "ADVISORY_MATCH",
                             "evidence_refs": [hit["evidence"]]})
    return findings


def image_available() -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True,
                              timeout=5, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
