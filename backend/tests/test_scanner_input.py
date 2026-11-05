import json
from pathlib import Path

import pytest

from app import scanner_input as staging


def test_volume_shares_only_current_input_and_rules_and_cleans_on_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source project"
    source.mkdir()
    nested = source / "src"
    nested.mkdir()
    (nested / "Example.java").write_text("class Example {}", encoding="utf-8")
    (tmp_path / "expected-secret.json").write_text("ANSWER", encoding="utf-8")
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({"rules": []}), encoding="utf-8")
    volume = tmp_path / "volume"
    volume.mkdir()
    monkeypatch.setenv("VULNGUARD_SCAN_VOLUME", "test-input")
    monkeypatch.setattr(staging, "SCAN_ROOT", volume)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(RuntimeError, match="CANCEL"):
        with staging.scanner_input(source.relative_to(tmp_path), rules) as (mounts, config, scan_path):
            job = next(volume.iterdir())
            assert (job / "source/src/Example.java").read_text() == "class Example {}"
            assert {p.relative_to(job).as_posix() for p in job.rglob("*") if p.is_file()} == {
                "source/src/Example.java", "rules.json",
            }
            assert config == "/input/rules.json" and scan_path == "/input/source"
            assert "readonly" in mounts[1] and f"volume-subpath={job.name}" in mounts[1]
            assert str(tmp_path) not in mounts[1]
            raise RuntimeError("CANCEL")
    assert not list(volume.iterdir())
    assert (nested / "Example.java").read_text() == "class Example {}"


def test_native_mounts_remain_read_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VULNGUARD_SCAN_VOLUME", raising=False)
    rules = tmp_path / "rules.json"
    rules.write_text("{}")
    with staging.scanner_input(tmp_path, rules) as (mounts, config, path):
        assert mounts == ["-v", f"{tmp_path.resolve()}:/src:ro",
                          "-v", f"{rules.resolve()}:/rules.json:ro"]
        assert config == "/rules.json" and path == "/src"


def test_volume_option_injection_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VULNGUARD_SCAN_VOLUME", "input,readonly=false")
    with pytest.raises(ValueError, match="INVALID_SCAN_VOLUME"):
        with staging.scanner_input(tmp_path, tmp_path / "rules.json"):
            pytest.fail("invalid volume was accepted")
