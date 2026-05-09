from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import tempfile
from typing import Iterable, Sequence


DEFAULT_EXTENSIONS = (".c", ".h")
DEFAULT_ENCODINGS = ("gb2312", "gbk", "gb18030")
DEFAULT_EXCLUDE_DIRS = (".git", ".hg", ".svn", "__pycache__")
UTF8_BOM = b"\xef\xbb\xbf"


@dataclass(frozen=True)
class ConvertResult:
    path: Path
    status: str
    encoding: str | None = None
    message: str = ""


def normalize_extensions(values: Iterable[str] | None) -> tuple[str, ...]:
    if not values:
        return DEFAULT_EXTENSIONS

    extensions: list[str] = []
    for value in values:
        for item in value.split(","):
            item = item.strip().lower()
            if not item:
                continue
            extensions.append(item if item.startswith(".") else f".{item}")

    return tuple(dict.fromkeys(extensions)) or DEFAULT_EXTENSIONS


def normalize_encodings(values: str | Sequence[str] | None) -> tuple[str, ...]:
    if not values:
        return DEFAULT_ENCODINGS
    if isinstance(values, str):
        raw_values = values.split(",")
    else:
        raw_values = values

    encodings = [value.strip() for value in raw_values if value.strip()]
    return tuple(dict.fromkeys(encodings)) or DEFAULT_ENCODINGS


def iter_source_files(
    root: Path,
    extensions: Sequence[str] = DEFAULT_EXTENSIONS,
    exclude_dirs: Sequence[str] = DEFAULT_EXCLUDE_DIRS,
) -> Iterable[Path]:
    root = root.resolve()
    wanted = {ext.lower() for ext in extensions}
    excluded = set(exclude_dirs)

    for current_root, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            dirname for dirname in dirnames if dirname not in excluded and not dirname.startswith(".")
        ]
        base = Path(current_root)
        for filename in filenames:
            path = base / filename
            if path.suffix.lower() in wanted:
                yield path


def decode_legacy(data: bytes, encodings: Sequence[str]) -> tuple[str, str] | None:
    for encoding in encodings:
        try:
            return encoding, data.decode(encoding, errors="strict")
        except UnicodeDecodeError:
            continue
        except LookupError as exc:
            raise ValueError(f"unknown encoding: {encoding}") from exc
    return None


def make_backup_path(path: Path) -> Path:
    backup = path.with_name(f"{path.name}.bak")
    if not backup.exists():
        return backup

    index = 1
    while True:
        candidate = path.with_name(f"{path.name}.bak.{index}")
        if not candidate.exists():
            return candidate
        index += 1


def write_bytes_atomic(path: Path, data: bytes) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(temp_path, path.stat().st_mode & 0o777)
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def convert_file(
    path: Path,
    *,
    encodings: Sequence[str] = DEFAULT_ENCODINGS,
    dry_run: bool = False,
    backup: bool = False,
    write_bom: bool = False,
) -> ConvertResult:
    data = path.read_bytes()

    if not data:
        return ConvertResult(path=path, status="empty", encoding="utf-8")
    if b"\x00" in data:
        return ConvertResult(path=path, status="binary", message="contains NUL byte")

    try:
        data.decode("utf-8-sig", errors="strict")
        return ConvertResult(path=path, status="utf8", encoding="utf-8")
    except UnicodeDecodeError:
        pass

    decoded = decode_legacy(data, encodings)
    if decoded is None:
        return ConvertResult(path=path, status="failed", message="not UTF-8 or configured legacy encoding")

    encoding, text = decoded
    if dry_run:
        return ConvertResult(path=path, status="would_convert", encoding=encoding)

    if backup:
        shutil.copy2(path, make_backup_path(path))

    output = text.encode("utf-8")
    if write_bom:
        output = UTF8_BOM + output
    write_bytes_atomic(path, output)
    return ConvertResult(path=path, status="converted", encoding=encoding)


def convert_tree(
    root: Path,
    *,
    extensions: Sequence[str] = DEFAULT_EXTENSIONS,
    exclude_dirs: Sequence[str] = DEFAULT_EXCLUDE_DIRS,
    encodings: Sequence[str] = DEFAULT_ENCODINGS,
    dry_run: bool = False,
    backup: bool = False,
    write_bom: bool = False,
) -> list[ConvertResult]:
    return [
        convert_file(
            path,
            encodings=encodings,
            dry_run=dry_run,
            backup=backup,
            write_bom=write_bom,
        )
        for path in iter_source_files(root, extensions=extensions, exclude_dirs=exclude_dirs)
    ]
