"""호스트 경로 대신 Docker 볼륨의 이번 입력만 읽기 전용으로 공유한다."""
from __future__ import annotations

import os
import re
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.safety import checked_tree

SCAN_ROOT = Path("/scan-input")


@contextmanager
def scanner_input(
    root: Path, rules: Path, *, config_name: str = "rules.json",
    extra_files: dict[str, Path] | None = None,
    empty_directories: tuple[str, ...] = (),
    neutralize_semgrep_ignore: bool = False,
) -> Iterator[tuple[list[str], str, str]]:
    root = root.resolve()
    files = checked_tree(root)
    volume = os.environ.get("PATCHLENS_SCAN_VOLUME") or os.environ.get("VULNGUARD_SCAN_VOLUME")
    if volume and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]+", volume):
        raise ValueError("INVALID_SCAN_VOLUME")
    # 스캐너에는 평가 정답, 앱 코드, 환경변수, Docker 소켓을 전달하지 않는다.
    # 수동 실행에서도 0700인 업로드 임시 폴더를 직접 마운트하지 않는다.
    # 원본 권한은 유지하고 복사본만 비루트 스캐너가 읽을 수 있도록 준비한다.
    with tempfile.TemporaryDirectory(prefix="scan-", dir=SCAN_ROOT if volume else None) as folder:
        staging = Path(folder).resolve()
        staging.chmod(0o755)
        source = staging / "source"
        source.mkdir(mode=0o755)
        source.chmod(0o755)
        for path in files:
            target = source / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            target.chmod(0o644)
        for directory in source.rglob("*"):
            if directory.is_dir():
                directory.chmod(0o755)
        if neutralize_semgrep_ignore:
            (source / ".semgrepignore").write_text("# PatchLens scan scope\n", encoding="utf-8")
            (source / ".semgrepignore").chmod(0o644)
        extras = {config_name: rules}
        if extra_files is not None:
            extras.update(extra_files)
        for relative, file in extras.items():
            target = staging / relative
            if (Path(relative).is_absolute() or ".." in Path(relative).parts
                    or not target.resolve().is_relative_to(staging) or relative.startswith("source/")):
                raise ValueError("INVALID_SCANNER_ASSET_PATH")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, target)
            target.chmod(0o644)
        for relative in empty_directories:
            target = staging / relative
            if not target.resolve().is_relative_to(staging):
                raise ValueError("INVALID_SCANNER_ASSET_PATH")
            target.mkdir(parents=True, exist_ok=True)
        for directory in staging.rglob("*"):
            if directory.is_dir():
                directory.chmod(0o755)
        if volume:
            yield (["--mount", f"type=volume,source={volume},target=/input,"
                    f"volume-subpath={staging.name},readonly"],
                   f"/input/{config_name}", "/input/source")
        else:
            if extra_files or empty_directories or config_name != "rules.json":
                yield ["-v", f"{staging}:/input:ro"], f"/input/{config_name}", "/input/source"
            else:
                yield (["-v", f"{source}:/src:ro", "-v", f"{staging / 'rules.json'}:/rules.json:ro"],
                       "/rules.json", "/src")
