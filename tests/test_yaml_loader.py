"""Focused tests for YAMLLoader include resolution and provenance behavior."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("ruamel.yaml")

from threadline.loader.yaml_loader import LoadedDocument, YAMLLoader

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "golden"


def _as_rel(path: Path) -> str:
    return str(path.relative_to(FIXTURE_ROOT).as_posix())


def test_load_golden_configuration_and_includes() -> None:
    loader = YAMLLoader()
    docs = loader.load(FIXTURE_ROOT)

    assert docs
    assert all(isinstance(d, LoadedDocument) for d in docs)

    rel_paths = {_as_rel(d.source_file) for d in docs}
    assert rel_paths == {
        "configuration.yaml",
        "automations.yaml",
        "domain/templates/sleep_state.yaml",
        "domain/automations/bedtime.yaml",
        "domain/helpers/input_boolean.yaml",
    }

    root_doc = next(d for d in docs if _as_rel(d.source_file) == "configuration.yaml")
    parsed = root_doc.parsed

    assert isinstance(parsed["automation"], list)
    assert parsed["automation"][0]["id"] == "bedtime_routine"
    assert isinstance(parsed["template"], list)
    assert len(parsed["template"]) == 2
    assert isinstance(parsed["threadline_domain_automations"], list)
    assert parsed["threadline_domain_automations"][0]["id"] == "sleep_monitor"
    assert isinstance(parsed["input_boolean"], dict)
    assert "bedtime_mode" in parsed["input_boolean"]


def test_include_dir_merge_list_is_sorted_deterministically(tmp_path: Path) -> None:
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "z.yaml").write_text("- zed\n", encoding="utf-8")
    (tmp_path / "parts" / "a.yaml").write_text("- alpha\n", encoding="utf-8")
    (tmp_path / "configuration.yaml").write_text("items: !include_dir_merge_list parts\n", encoding="utf-8")

    parsed = YAMLLoader().load_file(tmp_path / "configuration.yaml").parsed
    assert parsed["items"] == ["alpha", "zed"]


def test_ruamel_line_metadata_preserved_for_sleep_state() -> None:
    docs = YAMLLoader().load(FIXTURE_ROOT)
    sleep_doc = next(d for d in docs if _as_rel(d.source_file) == "domain/templates/sleep_state.yaml")

    assert hasattr(sleep_doc.parsed, "lc")
    assert sleep_doc.parsed.lc.line is not None
    # First template block should preserve node-level location metadata.
    assert hasattr(sleep_doc.parsed[0], "lc")


def test_secret_and_env_var_placeholders_are_deterministic(tmp_path: Path) -> None:
    (tmp_path / "configuration.yaml").write_text(
        "secret_val: !secret my_api_key\n"
        "env_scalar: !env_var THREADLINE_ENV\n"
        "env_with_default: !env_var [THREADLINE_ENV, fallback]\n",
        encoding="utf-8",
    )

    parsed = YAMLLoader().load_file(tmp_path / "configuration.yaml").parsed

    assert parsed["secret_val"] == "__secret__:my_api_key"
    assert parsed["env_scalar"] == "__env_var__:THREADLINE_ENV"
    assert parsed["env_with_default"] == "__env_var__:THREADLINE_ENV|fallback"
