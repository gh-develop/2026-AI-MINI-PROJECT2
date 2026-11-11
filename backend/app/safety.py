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
# 소스 언어 허용목록은 두지 않는다. UTF-8 텍스트 여부와 위험한 파일 종류를 검사한다.
DENIED_SUFFIXES = {".exe", ".dll", ".so", ".dylib", ".class", ".jar", ".war", ".pyc",
                   ".zip", ".gz", ".tar", ".7z", ".rar", ".pem", ".key", ".p12", ".pfx"}
DENIED_NAMES = {"id_rsa", "id_ed25519", ".npmrc", ".pypirc", "credentials", "credentials.json"}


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
    # BytesIO는 구체 클래스다. IDE의 BinaryIO 스텁 상속 판정만 이 생성문에서 제외한다.
    # noinspection PyAbstractClass
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError("ZIP_FILE_LIMIT")
        total = 0
        seen: set[str] = set()
        for item in infos:
            path = PurePosixPath(item.filename)
            if (not item.filename or not path.parts or "\\" in item.filename or ":" in item.filename
                    or path.is_absolute() or ".." in path.parts
                    or any(ord(c) < 32 for c in item.filename)
                    or any(part.rstrip(". ") != part or part.split(".")[0].upper() in {
                        "CON", "PRN", "AUX", "NUL", *[f"COM{i}" for i in range(1, 10)],
                        *[f"LPT{i}" for i in range(1, 10)]} for part in path.parts)):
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
            if ((not item.is_dir() and (path.suffix.lower() in DENIED_SUFFIXES
                    or path.name.casefold() in DENIED_NAMES or path.name.casefold().startswith(".env")))
                    or any(part.casefold() in (".git", ".ssh", ".aws") for part in path.parts)):
                raise ValueError("ZIP_UNSUPPORTED_FILE")
            if not item.is_dir():
                content = archive.read(item)
                if b"\x00" in content:
                    raise ValueError("ZIP_BINARY_FILE")
                try:
                    content.decode("utf-8-sig")
                except UnicodeError:
                    raise ValueError("ZIP_NON_UTF8_FILE") from None
        file_keys = {str(PurePosixPath(i.filename)).casefold() for i in infos if not i.is_dir()}
        if any(str(parent).casefold() in file_keys for item in infos
               for parent in PurePosixPath(item.filename).parents if str(parent) != "."):
            raise ValueError("ZIP_PATH_CONFLICT")
        return infos


def extract_zip(data: bytes, destination: Path) -> None:
    infos = validate_zip(data)
    if any(destination.iterdir()):
        raise ValueError("DESTINATION_NOT_EMPTY")
    # noinspection PyAbstractClass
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
