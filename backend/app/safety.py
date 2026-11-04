"""입력 파일은 실행하지 않는다. ZIP은 전체 검증 후 새 임시 디렉터리에만 푼다."""
from __future__ import annotations

import io
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

MAX_BYTES = 8 * 1024 * 1024
MAX_FILES = 200
ALLOWED = {".java", ".xml", ".md", ".txt", ".json"}


def checked_tree(root: Path) -> list[Path]:
    root = root.resolve()
    files: list[Path] = []
    total = 0
    for path in root.rglob("*"):
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError("SOURCE_LINK")
        if not path.resolve().is_relative_to(root):
            raise ValueError("SOURCE_ESCAPE")
        if path.is_file():
            total += path.stat().st_size
            files.append(path)
            if len(files) > MAX_FILES or total > MAX_BYTES:
                raise ValueError("SOURCE_LIMIT")
    return sorted(files)


def validate_zip(data: bytes) -> list[zipfile.ZipInfo]:
    if len(data) > MAX_BYTES:
        raise ValueError("ZIP_LIMIT")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError("ZIP_FILE_LIMIT")
        total = 0
        seen: set[str] = set()
        for item in infos:
            path = PurePosixPath(item.filename)
            if (not item.filename or "\\" in item.filename or ":" in item.filename
                    or path.is_absolute() or ".." in path.parts
                    or any(ord(c) < 32 for c in item.filename)):
                raise ValueError("ZIP_PATH")
            mode = item.external_attr >> 16
            if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError("ZIP_LINK")
            if item.flag_bits & 1:
                raise ValueError("ZIP_ENCRYPTED")
            key = str(path).casefold()
            if key in seen:
                raise ValueError("ZIP_DUPLICATE")
            seen.add(key)
            total += item.file_size
            if (total > MAX_BYTES or item.file_size > MAX_BYTES
                    or item.file_size > max(item.compress_size, 1) * 100):
                raise ValueError("ZIP_BOMB")
            if not item.is_dir() and path.suffix.lower() not in ALLOWED:
                raise ValueError("ZIP_UNSUPPORTED_FILE")
        return infos


def extract_zip(data: bytes, destination: Path) -> None:
    infos = validate_zip(data)
    if any(destination.iterdir()):
        raise ValueError("DESTINATION_NOT_EMPTY")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for item in infos:
            path = destination / item.filename
            if item.is_dir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as output:
                    output.write(archive.read(item))


def validate_github_url(url: str) -> tuple[str, str]:
    value = urlparse(url)
    parts = value.path.strip("/").removesuffix(".git").split("/")
    if (value.scheme != "https" or value.hostname != "github.com" or value.port is not None
            or value.username or value.password or value.query or value.fragment
            or len(parts) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", p) for p in parts)
            or any(p in (".", "..") for p in parts)):
        raise ValueError("URL_NOT_ALLOWED")
    return parts[0], parts[1]
