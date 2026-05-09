from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

from . import __version__
from .core import (
    DEFAULT_ENCODINGS,
    DEFAULT_EXCLUDE_DIRS,
    DEFAULT_EXTENSIONS,
    ConvertResult,
    convert_tree,
    normalize_encodings,
    normalize_extensions,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ansi2utf8",
        description="Recursively convert GB2312/GBK encoded Keil .c/.h files to UTF-8.",
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="Project directory to scan. Defaults to the current directory.",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Show files that would be converted without writing changes.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only check whether conversion is needed. Exit 1 when legacy files are found.",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Create a .bak copy before converting each file.",
    )
    parser.add_argument(
        "--write-bom",
        action="store_true",
        help="Write UTF-8 with BOM. By default UTF-8 is written without BOM.",
    )
    parser.add_argument(
        "--encoding",
        default=",".join(DEFAULT_ENCODINGS),
        help="Comma-separated legacy encodings to try after UTF-8 fails. Defaults to %(default)s.",
    )
    parser.add_argument(
        "--ext",
        action="append",
        default=None,
        help=f"Extensions to scan, comma-separated or repeated. Defaults to {','.join(DEFAULT_EXTENSIONS)}.",
    )
    parser.add_argument(
        "--exclude-dir",
        action="append",
        default=list(DEFAULT_EXCLUDE_DIRS),
        help="Directory name to skip. Can be repeated.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print skipped UTF-8, empty, and binary files too.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def format_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def print_result(result: ConvertResult, root: Path, verbose: bool) -> None:
    relative = format_path(result.path, root)
    if result.status == "converted":
        print(f"[convert] {relative} ({result.encoding} -> utf-8)")
    elif result.status == "would_convert":
        print(f"[would convert] {relative} ({result.encoding} -> utf-8)")
    elif result.status == "failed":
        print(f"[failed] {relative}: {result.message}", file=sys.stderr)
    elif verbose:
        print(f"[skip:{result.status}] {relative}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.exists():
        print(f"error: root does not exist: {root}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2

    try:
        encodings = normalize_encodings(args.encoding)
        extensions = normalize_extensions(args.ext)
        dry_run = args.dry_run or args.check
        results = convert_tree(
            root,
            extensions=extensions,
            exclude_dirs=args.exclude_dir,
            encodings=encodings,
            dry_run=dry_run,
            backup=args.backup,
            write_bom=args.write_bom,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    for result in results:
        print_result(result, root, args.verbose)

    counts = Counter(result.status for result in results)
    convertible = counts["converted"] + counts["would_convert"]
    print(
        "summary: "
        f"scanned={len(results)} "
        f"converted={counts['converted']} "
        f"would_convert={counts['would_convert']} "
        f"utf8={counts['utf8']} "
        f"empty={counts['empty']} "
        f"binary={counts['binary']} "
        f"failed={counts['failed']}"
    )

    if counts["failed"]:
        return 2
    if args.check and convertible:
        return 1
    return 0
