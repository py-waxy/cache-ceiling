from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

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


def test_check_missing_file_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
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
    assert code == 2
    assert "not found" in captured.err
    assert "3600s" not in captured.out


def test_check_invalid_json_exits_two(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not-json", encoding="utf-8")
    code = main(
        [
            "check",
            "--api",
            str(bad),
            "--web",
            str(ROOT / "examples" / "pass" / "web-ceilings.json"),
        ]
    )
    captured = capsys.readouterr()
    assert code == 2
    assert "invalid JSON" in captured.err


def test_export_without_settings_exits_two(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("DJANGO_SETTINGS_MODULE", raising=False)
    code = main(["export", "--output", str(tmp_path / "api-ceilings.json")])
    captured = capsys.readouterr()
    assert code == 2
    assert "DJANGO_SETTINGS_MODULE" in captured.err


def test_export_improperly_configured_exits_two(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "tests.django_settings")

    def boom(_path: Path) -> dict[str, object]:
        raise ImproperlyConfigured("Settings are not configured")

    monkeypatch.setattr("cache_ceiling.export.write_manifest", boom)
    code = main(["export", "--output", str(tmp_path / "api-ceilings.json")])
    captured = capsys.readouterr()
    assert code == 2
    assert "Settings are not configured" in captured.err


def test_export_writes_manifest(tmp_path: Path) -> None:
    import tests.urls as urls

    restore_registry(
        {
            urls.product_detail: 60,
            urls.private_detail: 0,
            urls.category_detail: 30,
        }
    )
    output = tmp_path / "api-ceilings.json"
    code = main(["export", "--output", str(output)])
    assert code == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    routes = {route["path"]: route["ceiling_seconds"] for route in data["routes"]}
    assert routes["/api/products/{slug}/"] == 60
    assert routes["/api/private/"] == 0
