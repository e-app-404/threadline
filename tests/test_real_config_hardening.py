"""Targeted hardening tests derived from real-config findings."""

from __future__ import annotations

import json
from pathlib import Path

from threadline.extractor.entity_ref import extract_references
from threadline.extractor.jinja_regex import JinjaRegexExtractor
from threadline.graph.builder import GraphBuilder
from threadline.loader.registry_loader import RegistryLoader
from threadline.loader.yaml_loader import YAMLLoader
from threadline.util.normalization import automation_entity_id_from_id, normalize_entity_id


def test_normalize_accepts_numeric_object_id_prefix() -> None:
    assert normalize_entity_id("sensor.0x7c31fafffef21715_battery") == "sensor.0x7c31fafffef21715_battery"


def test_normalize_rejects_invalid_entity_ids() -> None:
    for value in ["sensor.", "sensor.bad-id", "bad id", "sensor.bad.id"]:
        try:
            normalize_entity_id(value)
            assert False, f"Expected ValueError for {value!r}"
        except ValueError:
            pass


def test_registry_loader_accepts_numeric_object_id_prefix(tmp_path: Path) -> None:
    payload = {
        "data": {
            "entities": [
                {"entity_id": "sensor.0x7c31fafffef21715_battery", "platform": "mqtt"},
                {"entity_id": "device_tracker.00_24_e4_89_bb_ce", "platform": "device_tracker"},
            ]
        }
    }
    registry_path = tmp_path / "core.entity_registry"
    registry_path.write_text(json.dumps(payload), encoding="utf-8")

    loaded = RegistryLoader().load(registry_path)
    assert "sensor.0x7c31fafffef21715_battery" in loaded
    assert "device_tracker.00_24_e4_89_bb_ce" in loaded


def test_automation_entity_id_from_uuid_like_id() -> None:
    raw = "d2d8775b-e666-4fb4-976d-02b4d9c5a396"
    assert automation_entity_id_from_id(raw) == "automation.d2d8775b_e666_4fb4_976d_02b4d9c5a396"


def test_builder_handles_uuid_style_automation_ids(tmp_path: Path) -> None:
    config_dir = tmp_path
    (config_dir / ".storage").mkdir(parents=True)
    (config_dir / "configuration.yaml").write_text("automation: !include automations.yaml\n", encoding="utf-8")
    (config_dir / "automations.yaml").write_text(
        "- id: d2d8775b-e666-4fb4-976d-02b4d9c5a396\n"
        "  alias: UUID Automation\n"
        "  trigger:\n"
        "    - platform: state\n"
        "      entity_id: sensor.source\n",
        encoding="utf-8",
    )
    (config_dir / ".storage" / "core.entity_registry").write_text(
        json.dumps(
            {
                "data": {
                    "entities": [
                        {
                            "entity_id": "automation.d2d8775b_e666_4fb4_976d_02b4d9c5a396",
                            "platform": "automation",
                        },
                        {"entity_id": "sensor.source", "platform": "mqtt"},
                    ]
                }
            }
        ),
        encoding="utf-8",
    )

    docs = YAMLLoader().load(config_dir)
    registry = RegistryLoader().load(config_dir / ".storage" / "core.entity_registry")
    refs = []
    for doc in docs:
        if doc.source_file.name != "configuration.yaml":
            refs.extend(extract_references(doc.parsed, doc.source_file))

    graph = GraphBuilder(config_dir, docs, registry, refs).build()
    assert "automation.d2d8775b_e666_4fb4_976d_02b4d9c5a396" in graph.entity_nodes


def test_regex_fallback_ignores_non_entity_dotted_attributes(tmp_path: Path) -> None:
    refs = JinjaRegexExtractor().extract(
        template_text="{{ (now() - now()).days }} {{ delta.seconds }}",
        source_file=tmp_path / "template.yaml",
        context_type="value_template",
        source_entity="sensor.test",
    )
    assert refs == []


def test_yaml_keys_extracts_plural_triggers_conditions_actions(tmp_path: Path) -> None:
    parsed = [
        {
            "alias": "Kitchen Vibrations",
            "triggers": [{"platform": "state", "entity_id": "binary_sensor.vibration_alpha"}],
            "conditions": [{"condition": "state", "entity_id": "binary_sensor.door_alpha"}],
            "actions": [
                {
                    "service": "light.turn_on",
                    "target": {"entity_id": ["light.kitchen_alpha"]},
                }
            ],
        }
    ]

    refs = extract_references(parsed, tmp_path / "automation.yaml")
    ids = {ref.entity_id for ref in refs}
    assert "binary_sensor.vibration_alpha" in ids
    assert "binary_sensor.door_alpha" in ids
    assert "light.kitchen_alpha" in ids


def test_automation_alias_fallback_sets_automation_source(tmp_path: Path) -> None:
    parsed = [
        {
            "alias": "Kitchen Vibrations",
            "triggers": [{"platform": "state", "entity_id": "binary_sensor.vibration_alpha"}],
        }
    ]

    refs = extract_references(parsed, tmp_path / "automation.yaml")
    assert refs
    assert any((ref.raw_match or "").startswith("source=automation.kitchen_vibrations") for ref in refs)


def test_ast_extracts_template_attribute_jinja_calls(tmp_path: Path) -> None:
    parsed = [
        {
            "sensor": [
                {
                    "name": "Presence Summary",
                    "unique_id": "presence_summary",
                    "state": "{{ states('sensor.primary_state') }}",
                    "attributes": {
                        "extra_state": "{{ states('sensor.secondary_state') }}",
                    },
                }
            ]
        }
    ]

    refs = extract_references(parsed, tmp_path / "template.yaml")
    ids = {ref.entity_id for ref in refs}
    assert "sensor.primary_state" in ids
    assert "sensor.secondary_state" in ids


def test_yaml_keys_extracts_actions_data_entity_id(tmp_path: Path) -> None:
    parsed = [
        {
            "alias": "Data Target",
            "actions": [
                {
                    "service": "python_script.do_thing",
                    "data": {"entity_id": "zone.home"},
                }
            ],
        }
    ]

    refs = extract_references(parsed, tmp_path / "automation.yaml")
    matches = [r for r in refs if r.entity_id == "zone.home"]
    assert matches
    assert any((r.raw_match or "").endswith("edge=calls_service") for r in matches)


def test_extracts_trend_platform_sensor_entity_id_as_reads_state(tmp_path: Path) -> None:
    parsed = [
        {
            "platform": "trend",
            "sensors": {
                "ambient_temp_rising": {
                    "entity_id": "sensor.ambient_temperature_outdoor",
                },
                "sun_elevation_trend": {
                    "entity_id": "sun.sun",
                },
            },
        }
    ]

    refs = extract_references(parsed, tmp_path / "trends.yaml")
    by_target = {(r.entity_id, r.raw_match) for r in refs}
    assert ("sensor.ambient_temperature_outdoor", "source=binary_sensor.ambient_temp_rising;edge=reads_state") in by_target
    assert ("sun.sun", "source=binary_sensor.sun_elevation_trend;edge=reads_state") in by_target
