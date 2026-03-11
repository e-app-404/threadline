"""Focused hardening tests for Phase 1 robustness beyond golden fixture shape."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("ruamel.yaml")
pytest.importorskip("jinja2")
pytest.importorskip("networkx")

from threadline.extractor.entity_ref import extract_references
from threadline.extractor.jinja_ast import JinjaASTExtractor
from threadline.extractor.yaml_keys import YAMLKeyExtractor
from threadline.graph.builder import GraphBuilder
from threadline.graph.model import (
    ConfigSurfaceNode,
    DependencyGraph,
    EdgeType,
    EntityNode,
    EvidenceTier,
    ReferenceEvidence,
    SourceLocation,
)
from threadline.loader.registry_loader import RegistryLoader
from threadline.loader.yaml_loader import LoadedDocument, YAMLLoader


def test_yaml_key_extractor_covers_entities_list(tmp_path: Path) -> None:
    payload = {
        "id": "group_like",
        "entities": ["light.kitchen", "switch.fan"],
    }
    refs = YAMLKeyExtractor().extract(payload, tmp_path / "x.yaml", "automation.group_like")
    ids = sorted(r.entity_id for r in refs if r.source_location.context_type == "entities")
    assert ids == ["light.kitchen", "switch.fan"]
    assert all(r.evidence_tier == EvidenceTier.A for r in refs)


def test_jinja_ast_extracts_states_attribute_form(tmp_path: Path) -> None:
    template = "{{ states.binary_sensor.withings_in_bed.state }}"
    refs = JinjaASTExtractor().extract(
        template_text=template,
        source_file=tmp_path / "t.yaml",
        context_type="value_template",
        source_entity="binary_sensor.test",
    )
    assert any(r.entity_id == "binary_sensor.withings_in_bed" for r in refs)


def test_builder_ignores_service_without_entity_target(tmp_path: Path) -> None:
    config_dir = tmp_path
    (config_dir / ".storage").mkdir(parents=True)
    (config_dir / "configuration.yaml").write_text("automation: !include automations.yaml\n", encoding="utf-8")
    (config_dir / "automations.yaml").write_text(
        "- id: no_target\n"
        "  alias: No Target\n"
        "  action:\n"
        "    - service: logbook.log\n"
        "      data:\n"
        "        message: hello\n",
        encoding="utf-8",
    )
    (config_dir / ".storage" / "core.entity_registry").write_text(
        '{"data": {"entities": [{"entity_id": "automation.no_target", "platform": "automation"}]}}',
        encoding="utf-8",
    )

    docs = YAMLLoader().load(config_dir)
    registry = RegistryLoader().load(config_dir / ".storage" / "core.entity_registry")
    refs: list[ReferenceEvidence] = []
    for doc in docs:
        if doc.source_file.name != "configuration.yaml":
            refs.extend(extract_references(doc.parsed, doc.source_file))

    graph = GraphBuilder(config_dir, docs, registry, refs).build()
    no_target_calls = [
        e for e in graph.edges if e.source == "automation.no_target" and e.edge_type == EdgeType.CALLS_SERVICE
    ]
    assert no_target_calls == []


def test_edge_merge_uses_highest_confidence() -> None:
    graph = DependencyGraph(
        entity_nodes={
            "sensor.a": EntityNode(entity_id="sensor.a", domain="sensor", registered=False),
            "sensor.b": EntityNode(entity_id="sensor.b", domain="sensor", registered=False),
        },
        surface_nodes={
            "f.yaml": ConfigSurfaceNode(surface_id="f.yaml", surface_type="yaml_file", file_path=Path("f.yaml")),
        },
    )
    refs = [
        ReferenceEvidence(
            entity_id="sensor.b",
            source_location=SourceLocation(Path("f.yaml"), 1, 1, "value_template"),
            extraction_method="jinja_ast",
            evidence_tier=EvidenceTier.A,
            raw_match="source=sensor.a;edge=reads_state",
        ),
        ReferenceEvidence(
            entity_id="sensor.b",
            source_location=SourceLocation(Path("f.yaml"), 2, 1, "value_template"),
            extraction_method="regex",
            evidence_tier=EvidenceTier.C,
            raw_match="source=sensor.a;edge=reads_state",
        ),
    ]
    builder = GraphBuilder(Path("."), [LoadedDocument(Path("f.yaml"), {})], {}, refs)
    built = builder.build()
    edge = next(e for e in built.edges if e.source == "sensor.a" and e.target == "sensor.b")
    assert edge.evidence_tier == EvidenceTier.A
    assert edge.confidence_score == 1.0


def test_sleep_chain_direction_and_impact_queries(tmp_path: Path) -> None:
    config_dir = tmp_path
    (config_dir / ".storage").mkdir(parents=True)
    (config_dir / "configuration.yaml").write_text("template: !include sleep_state.yaml\n", encoding="utf-8")
    (config_dir / "sleep_state.yaml").write_text(
        "- binary_sensor:\n"
        "    - name: Evert Sleep In Bed\n"
        "      unique_id: evert_sleep_in_bed\n"
        "      state: \"{{ is_state('binary_sensor.withings_in_bed', 'on') }}\"\n"
        "    - name: Evert Sleep Asleep\n"
        "      unique_id: evert_sleep_asleep\n"
        "      state: \"{{ is_state('binary_sensor.evert_sleep_probably_asleep', 'on') }}\"\n"
        "- sensor:\n"
        "    - name: Evert Sleep Confidence\n"
        "      unique_id: evert_sleep_confidence\n"
        "      state: \"{{ 80 }}\"\n"
        "    - name: Evert Sleep State\n"
        "      unique_id: evert_sleep_state\n"
        "      state: >\n"
        "        {{\n"
        "          'asleep' if is_state('binary_sensor.evert_sleep_asleep', 'on')\n"
        "          else states('sensor.evert_sleep_confidence')\n"
        "        }}\n",
        encoding="utf-8",
    )
    (config_dir / ".storage" / "core.entity_registry").write_text(
        "{\"data\": {\"entities\": ["
        "{\"entity_id\": \"binary_sensor.withings_in_bed\", \"platform\": \"binary_sensor\"},"
        "{\"entity_id\": \"binary_sensor.evert_sleep_probably_asleep\", \"platform\": \"binary_sensor\"},"
        "{\"entity_id\": \"binary_sensor.evert_sleep_in_bed\", \"platform\": \"template\"},"
        "{\"entity_id\": \"binary_sensor.evert_sleep_asleep\", \"platform\": \"template\"},"
        "{\"entity_id\": \"sensor.evert_sleep_confidence\", \"platform\": \"template\"},"
        "{\"entity_id\": \"sensor.evert_sleep_state\", \"platform\": \"template\"}"
        "]}}",
        encoding="utf-8",
    )

    docs = YAMLLoader().load(config_dir)
    registry = RegistryLoader().load(config_dir / ".storage" / "core.entity_registry")
    refs: list[ReferenceEvidence] = []
    for doc in docs:
        if doc.source_file.name != "configuration.yaml":
            refs.extend(extract_references(doc.parsed, doc.source_file))

    graph = GraphBuilder(config_dir, docs, registry, refs).build()
    edge_set = {(e.source, e.target, e.edge_type) for e in graph.edges}

    # Direction contract: reader -> dependency for READS_STATE
    assert ("binary_sensor.evert_sleep_in_bed", "binary_sensor.withings_in_bed", EdgeType.READS_STATE) in edge_set
    assert ("binary_sensor.withings_in_bed", "binary_sensor.evert_sleep_in_bed", EdgeType.READS_STATE) not in edge_set

    # Query contract: downstream() returns impacted dependents of a changed entity.
    downstream = graph.downstream_entities("binary_sensor.withings_in_bed")
    assert "binary_sensor.evert_sleep_in_bed" in downstream


def test_automation_trigger_service_edges_from_plural_keys(tmp_path: Path) -> None:
    config_dir = tmp_path
    (config_dir / ".storage").mkdir(parents=True)
    (config_dir / "configuration.yaml").write_text("automation: !include automations.yaml\n", encoding="utf-8")
    (config_dir / "automations.yaml").write_text(
        "- alias: Kitchen Motion\n"
        "  triggers:\n"
        "    - platform: state\n"
        "      entity_id: binary_sensor.kitchen_motion\n"
        "  actions:\n"
        "    - service: light.turn_on\n"
        "      target:\n"
        "        entity_id: light.kitchen\n",
        encoding="utf-8",
    )
    (config_dir / ".storage" / "core.entity_registry").write_text(
        '{"data": {"entities": ['
        '{"entity_id": "automation.kitchen_motion", "platform": "automation"},'
        '{"entity_id": "binary_sensor.kitchen_motion", "platform": "binary_sensor"},'
        '{"entity_id": "light.kitchen", "platform": "light"}'
        ']}}',
        encoding="utf-8",
    )

    docs = YAMLLoader().load(config_dir)
    registry = RegistryLoader().load(config_dir / ".storage" / "core.entity_registry")
    refs: list[ReferenceEvidence] = []
    for doc in docs:
        if doc.source_file.name != "configuration.yaml":
            refs.extend(extract_references(doc.parsed, doc.source_file))

    graph = GraphBuilder(config_dir, docs, registry, refs).build()
    edge_set = {(e.source, e.target, e.edge_type) for e in graph.edges}
    assert (
        "automation.kitchen_motion",
        "binary_sensor.kitchen_motion",
        EdgeType.TRIGGERS_ON,
    ) in edge_set
    assert (
        "automation.kitchen_motion",
        "light.kitchen",
        EdgeType.CALLS_SERVICE,
    ) in edge_set
