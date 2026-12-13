from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from cache_ceiling.cli import main
from cache_ceiling.discover import (
    DiscoverError,
    concrete_probe_path,
    discover_routes,
    list_urlconf_routes,
    load_paths_file,
    parse_cache_control,
)


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("public, max-age=60", 60),
        ("max-age=0", 0),
        ("no-store", 0),
        ("private, no-store", 0),
        ("public, max-age=60, no-store", 0),
        (None, None),
        ("", None),
        ("no-cache", None),
    ],
)
def test_parse_cache_control(header: str | None, expected: int | None) -> None:
    assert parse_cache_control(header) == expected


def test_concrete_probe_path_substitutes_params() -> None:
    assert concrete_probe_path("/api/products/{slug}/") == "/api/products/sample/"
    assert concrete_probe_path("/api/items/{pk}/") == "/api/items/1/"


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api/products/"):
            self.send_response(200)
            self.send_header("Cache-Control", "public, max-age=60")
            self.end_headers()
            self.wfile.write(b"ok")
            return
        if self.path.startswith("/api/private"):
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b"secret")
            return
        if self.path.startswith("/api/missing"):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"bare")
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return


@pytest.fixture
def api_server() -> str:
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    yield f"http://{host}:{port}"
    server.shutdown()


def test_discover_routes_from_live_headers(api_server: str) -> None:
    manifest = discover_routes(
        api_server,
        ["/api/products/{slug}/", "/api/private/"],
    )
    routes = {row["path"]: row["ceiling_seconds"] for row in manifest["routes"]}
    assert routes == {
        "/api/products/{slug}/": 60,
        "/api/private/": 0,
    }


def test_discover_skips_missing_header(api_server: str) -> None:
    manifest = discover_routes(
        api_server,
        ["/api/products/{slug}/", "/api/missing/"],
    )
    assert [row["path"] for row in manifest["routes"]] == ["/api/products/{slug}/"]


def test_discover_strict_fails_on_missing_header(api_server: str) -> None:
    with pytest.raises(DiscoverError, match="usable Cache-Control"):
        discover_routes(
            api_server,
            ["/api/missing/"],
            strict=True,
        )


def test_load_paths_file(tmp_path: Path) -> None:
    path = tmp_path / "paths.txt"
    path.write_text(
        "# comment\n/api/products/{slug}/\napi/private/\n\n",
        encoding="utf-8",
    )
    assert load_paths_file(path) == [
        "/api/products/{slug}/",
        "/api/private/",
    ]


def test_cli_discover_paths_file(
    api_server: str,
    tmp_path: Path,
) -> None:
    paths = tmp_path / "paths.txt"
    paths.write_text("/api/products/{slug}/\n", encoding="utf-8")
    output = tmp_path / "api-ceilings.json"
    code = main(
        [
            "discover",
            "--base-url",
            api_server,
            "--paths-file",
            str(paths),
            "--output",
            str(output),
        ]
    )
    assert code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["routes"] == [{"path": "/api/products/{slug}/", "ceiling_seconds": 60}]


def test_cli_discover_requires_one_source(
    api_server: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "discover",
            "--base-url",
            api_server,
            "--output",
            str(tmp_path / "out.json"),
        ]
    )
    assert code == 2
    assert "--paths-file or --urlconf" in capsys.readouterr().err


def test_cli_discover_strict_exits_two(
    api_server: str,
    tmp_path: Path,
) -> None:
    paths = tmp_path / "paths.txt"
    paths.write_text("/api/missing/\n", encoding="utf-8")
    code = main(
        [
            "discover",
            "--base-url",
            api_server,
            "--paths-file",
            str(paths),
            "--output",
            str(tmp_path / "out.json"),
            "--strict",
        ]
    )
    assert code == 2


def test_list_urlconf_routes_includes_undecorated() -> None:
    routes = list_urlconf_routes()
    assert "/api/products/{slug}/" in routes
    assert "/api/plain/" in routes
