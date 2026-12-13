from __future__ import annotations

import json
from pathlib import Path

import pytest

from cache_ceiling.cli import main
from cache_ceiling.django import restore_registry

ROOT = Path(__file__).resolve().parents[1]


def test_check_fail_example_exits_one(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        [
            "check",
            "--api",
            str(ROOT / "examples" / "fail" / "api-ceilings.json"),
            "--web",
            str(ROOT / "examples" / "fail" / "web-ceilings.json"),
        ]
    )
    captured = capsys.readouterr()
    assert code == 1
    assert "/products/[slug]" in captured.out
    assert "/api/products/{slug}/" in captured.out
    assert "3600s" in captured.out
    assert "60s" in captured.out


def test_check_pass_example_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        [
            "check",
            "--api",
            str(ROOT / "examples" / "pass" / "api-ceilings.json"),
            "--web",
            str(ROOT / "examples" / "pass" / "web-ceilings.json"),
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""


def test_check_missing_file_exits_nonzero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "check",
            "--api",
            str(ROOT / "examples" / "missing-api.json"),
            "--web",
            str(ROOT / "examples" / "pass" / "web-ceilings.json"),
        ]
    )
    captured = capsys.readouterr()
    assert code != 0
    assert "not found" in captured.err
    assert "3600s" not in captured.out


def test_export_writes_manifest(tmp_path: Path) -> None:
    import tests.urls as urls

    restore_registry(
        {
            urls.product_detail: 60,
            urls.private_detail: 0,
        }
    )
    output = tmp_path / "api-ceilings.json"
    code = main(["export", "--output", str(output)])
    assert code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    routes = {route["path"]: route["ceiling_seconds"] for route in data["routes"]}
    assert routes["/api/products/{slug}/"] == 60
    assert routes["/api/private/"] == 0
