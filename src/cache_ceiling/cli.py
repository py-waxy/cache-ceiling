"""Command-line interface for cache-ceiling."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from cache_ceiling.compare import ManifestError, compare
from cache_ceiling.report import render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cache-ceiling")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Compare API and web cache ceilings")
    check.add_argument("--api", required=True, help="Path to the API manifest")
    check.add_argument("--web", required=True, help="Path to the web manifest")

    export = sub.add_parser("export", help="Export Django view ceilings")
    export.add_argument(
        "--output",
        required=True,
        help="Path to write the API manifest",
    )

    args = parser.parse_args(argv)
    if args.command == "check":
        return _cmd_check(args.api, args.web)
    if args.command == "export":
        return _cmd_export(args.output)
    parser.error(f"unknown command: {args.command}")
    return 2


def _cmd_check(api: str, web: str) -> int:
    try:
        findings = compare(api, web)
    except ManifestError as exc:
        print(f"cache-ceiling: {exc}", file=sys.stderr)
        return 2
    text = render(findings)
    if text:
        print(text)
    return 1 if findings else 0


def _cmd_export(output: str) -> int:
    if not os.environ.get("DJANGO_SETTINGS_MODULE"):
        print(
            "cache-ceiling: set DJANGO_SETTINGS_MODULE to your Django settings module",
            file=sys.stderr,
        )
        return 2
    try:
        from django.core.exceptions import ImproperlyConfigured

        from cache_ceiling.export import ExportError, write_manifest
    except ImportError as exc:
        print(f"cache-ceiling: Django is required for export: {exc}", file=sys.stderr)
        return 2
    try:
        write_manifest(Path(output))
    except ExportError as exc:
        print(f"cache-ceiling: {exc}", file=sys.stderr)
        return 2
    except ImproperlyConfigured as exc:
        print(f"cache-ceiling: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
