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

    discover = sub.add_parser(
        "discover",
        help="Probe Cache-Control from a running API into an API manifest",
    )
    discover.add_argument(
        "--base-url",
        required=True,
        help="Base URL of the running API (e.g. http://127.0.0.1:8000)",
    )
    discover.add_argument(
        "--output",
        required=True,
        help="Path to write the API manifest",
    )
    discover.add_argument(
        "--paths-file",
        help="File with one route path per line",
    )
    discover.add_argument(
        "--urlconf",
        action="store_true",
        help="Walk Django URLconf routes (requires DJANGO_SETTINGS_MODULE)",
    )
    discover.add_argument(
        "--strict",
        action="store_true",
        help="Fail if any route lacks a usable Cache-Control ceiling",
    )

    args = parser.parse_args(argv)
    if args.command == "check":
        return _cmd_check(args.api, args.web)
    if args.command == "export":
        return _cmd_export(args.output)
    if args.command == "discover":
        return _cmd_discover(
            base_url=args.base_url,
            output=args.output,
            paths_file=args.paths_file,
            urlconf=args.urlconf,
            strict=args.strict,
        )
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


def _cmd_discover(
    *,
    base_url: str,
    output: str,
    paths_file: str | None,
    urlconf: bool,
    strict: bool,
) -> int:
    if bool(paths_file) == bool(urlconf):
        print(
            "cache-ceiling: discover requires exactly one of --paths-file or --urlconf",
            file=sys.stderr,
        )
        return 2
    try:
        from cache_ceiling.discover import (
            DiscoverError,
            discover_routes,
            list_urlconf_routes,
            load_paths_file,
            write_discovered_manifest,
        )
    except ImportError as exc:
        print(f"cache-ceiling: {exc}", file=sys.stderr)
        return 2

    try:
        if paths_file:
            routes = load_paths_file(paths_file)
        else:
            if not os.environ.get("DJANGO_SETTINGS_MODULE"):
                print(
                    "cache-ceiling: set DJANGO_SETTINGS_MODULE for --urlconf",
                    file=sys.stderr,
                )
                return 2
            routes = list_urlconf_routes()
        manifest = discover_routes(base_url, routes, strict=strict)
        write_discovered_manifest(output, manifest)
    except DiscoverError as exc:
        print(f"cache-ceiling: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
