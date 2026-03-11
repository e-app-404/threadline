"""
test_golden_fixture.py

End-to-end acceptance harness for threadline Phase 1.
All tests run against the fixture in tests/fixtures/golden/.
No test reads from /Volumes/config or any live HA installation.
"""

import pytest
from pathlib import Path

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "golden"

EXPECTED_ENTITY_NODES = 14
EXPECTED_SURFACE_NODES = 5
EXPECTED_TIER_A_ENTITY_EDGES = 16
EXPECTED_TIER_B_EDGES = 4
EXPECTED_ORPHAN_COUNT = 1
EXPECTED_ORPHAN_ID = "switch.renamed_entity_old_id"
IMPACT_TARGET = "binary_sensor.withings_in_bed"
EXPECTED_IMPACT_ENTITIES = 7
EXPECTED_IMPACT_FILES = 3


@pytest.fixture(scope="module")
def graph():
    pytest.importorskip("ruamel.yaml")
    pytest.importorskip("networkx")

    from threadline.extractor.entity_ref import extract_references
    from threadline.graph.builder import GraphBuilder
    from threadline.loader.registry_loader import RegistryLoader
    from threadline.loader.yaml_loader import YAMLLoader

    loader = YAMLLoader()
    docs = loader.load(FIXTURE_ROOT)

    registry = RegistryLoader().load(FIXTURE_ROOT / ".storage" / "core.entity_registry")

    references = []
    for doc in docs:
        if doc.source_file.name == "configuration.yaml":
            continue
        references.extend(extract_references(doc.parsed, doc.source_file))

    return GraphBuilder(
        config_dir=FIXTURE_ROOT,
        loaded_documents=docs,
        registry_entities=registry,
        references=references,
    ).build()


def test_entity_node_count(graph):
    assert len(graph.entity_nodes) == EXPECTED_ENTITY_NODES


def test_surface_node_count(graph):
    assert len(graph.surface_nodes) == EXPECTED_SURFACE_NODES


def test_tier_a_entity_edge_count(graph):
    from threadline.graph.model import EvidenceTier, EdgeType
    tier_a_entity_edges = [
        e for e in graph.edges
        if e.evidence_tier == EvidenceTier.A
        and e.edge_type not in (EdgeType.DEFINES, EdgeType.CONTAINS_ENTITY,
                                 EdgeType.REFERENCES, EdgeType.DEFINED_IN)
    ]
    assert len(tier_a_entity_edges) == EXPECTED_TIER_A_ENTITY_EDGES


def test_tier_b_edge_count(graph):
    from threadline.graph.model import EvidenceTier
    # Count edges that carry at least one Tier-B ReferenceEvidence record
    tier_b_contributed = [
        e for e in graph.edges
        if any(r.evidence_tier == EvidenceTier.B for r in e.references)
    ]
    assert len(tier_b_contributed) == EXPECTED_TIER_B_EDGES


def test_orphan_count(graph):
    from threadline.graph.queries import find_orphans
    orphans = find_orphans(graph)
    assert len(orphans) == EXPECTED_ORPHAN_COUNT


def test_orphan_identity(graph):
    from threadline.graph.queries import find_orphans
    orphans = find_orphans(graph)
    orphan_ids = [o.entity_id for o in orphans]
    assert EXPECTED_ORPHAN_ID in orphan_ids


def test_no_false_positive_orphans(graph):
    from threadline.graph.queries import find_orphans
    orphans = find_orphans(graph)
    false_positives = [o for o in orphans if o.entity_id != EXPECTED_ORPHAN_ID]
    assert len(false_positives) == 0


def test_impact_entity_count(graph):
    downstream = graph.downstream_entities(IMPACT_TARGET)
    assert len(downstream) == EXPECTED_IMPACT_ENTITIES


def test_impact_file_count(graph):
    files = graph.file_impact(IMPACT_TARGET)
    assert len(files) == EXPECTED_IMPACT_FILES


def test_tier_assignment_correctness(graph):
    # At least one edge to binary_sensor.withings_in_bed must be Tier A
    from threadline.graph.model import EvidenceTier
    edges_to_target = [e for e in graph.edges if e.target == IMPACT_TARGET]
    assert any(e.evidence_tier == EvidenceTier.A for e in edges_to_target), \
        "Expected at least one Tier-A edge targeting binary_sensor.withings_in_bed"


def test_provenance_parse_creates_tier_b(graph):
    from threadline.graph.model import EvidenceTier
    tier_b_evidence = [
        r
        for e in graph.edges
        for r in e.references
        if r.evidence_tier == EvidenceTier.B
    ]
    assert len(tier_b_evidence) >= EXPECTED_TIER_B_EDGES


def test_json_export_valid(graph, tmp_path):
    from threadline.output.json_export import export_json
    out = tmp_path / "graph.json"
    export_json(graph, out)
    import json
    data = json.loads(out.read_text())
    assert "entity_nodes" in data
    assert "edges" in data


def test_dot_export_valid(graph, tmp_path):
    from threadline.output.dot_export import export_dot
    out = tmp_path / "graph.dot"
    export_dot(graph, out)
    content = out.read_text()
    assert content.strip().startswith("digraph")
    assert "}" in content


def test_include_resolution(graph):
    # sleep_state.yaml must have been loaded and produce surface nodes
    assert "domain/templates/sleep_state.yaml" in graph.surface_nodes


def test_source_location_line_provenance(graph):
    # At least one edge originating from sleep_state.yaml must have non-null line
    sleep_surface_edges = [
        r
        for e in graph.edges
        for r in e.references
        if "sleep_state.yaml" in str(r.source_location.file_path)
    ]
    assert any(r.source_location.line is not None for r in sleep_surface_edges), \
        "Expected non-null line provenance from domain/templates/sleep_state.yaml"
