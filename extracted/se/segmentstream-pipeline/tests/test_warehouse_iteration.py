"""Iteration lifetime extends through publication and fails closed on nonconvergence."""

import dagster as dg
import ibis
import pytest
from test_resource import RecordingBackend, resource

import segmentstream as s
from segmentstream.warehouse._io_manager import _WarehouseIOManager


def warehouse_with_outcomes(*outcomes):
    """Record warehouse operations while controlling scalar convergence outcomes."""
    backend = RecordingBackend()
    results = iter(outcomes)
    backend.execute = lambda expression, limit=None: next(results)
    warehouse = resource()
    warehouse._backend = backend
    return warehouse, backend


def test_iteration_retains_final_state_until_io_publication():
    warehouse, backend = warehouse_with_outcomes(True, False)
    initial = ibis.table({"label": "int64"}, name="nodes")
    result = warehouse.iterate(
        initial,
        step=lambda current: current.mutate(label=current.label - 1),
        changed=lambda current, following: current.label.max() != following.label.max(),
        max_iterations=3,
    )
    assert len(backend.created) == 3
    assert len(backend.dropped) == 2
    assert result.op().name in warehouse._scratch_tables
    _WarehouseIOManager(warehouse).handle_output(
        dg.build_output_context(asset_key=["silver", "labels"]), result
    )
    assert backend.created[-1]["name"] == "labels"
    assert result.op().name not in {row["name"] for row in backend.dropped}
    warehouse.teardown_after_execution(dg.build_init_resource_context())
    assert result.op().name in {row["name"] for row in backend.dropped}
    assert backend.disconnected


def test_nonconvergence_never_returns_a_publishable_result():
    warehouse, backend = warehouse_with_outcomes(True, True)
    with pytest.raises(s.WarehouseMaterializationError, match="did not converge"):
        warehouse.iterate(
            ibis.table({"id": "int64"}, name="nodes"),
            step=lambda current: current,
            changed=lambda current, following: ibis.literal(True),
            max_iterations=2,
        )
    warehouse.teardown_after_execution(dg.build_init_resource_context())
    assert len(backend.created) == len(backend.dropped)


@pytest.mark.parametrize("failure", ["schema", "column", "null"])
def test_iteration_rejects_invalid_step_contracts(failure):
    warehouse, backend = warehouse_with_outcomes(None)
    with pytest.raises(s.WarehouseMaterializationError):
        warehouse.iterate(
            ibis.table({"id": "int64"}, name="nodes"),
            step=lambda current: (
                current.select(other=current.id) if failure == "schema" else current
            ),
            changed=lambda current, following: (
                current.id > 0 if failure == "column" else ibis.null("boolean")
            ),
        )
    warehouse.teardown_after_execution(dg.build_init_resource_context())
    assert len(backend.created) == len(backend.dropped)


def test_cleanup_attempts_every_table_and_preserves_primary_failure(caplog):
    warehouse, backend = warehouse_with_outcomes()
    warehouse.materialize_scratch(ibis.table({"id": "int64"}, name="first"))
    warehouse.materialize_scratch(ibis.table({"id": "int64"}, name="second"))
    attempted = []

    def broken_drop(name, **options):
        attempted.append(name)
        raise RuntimeError("fixture cleanup failure")

    backend.drop_table = broken_drop
    with pytest.raises(ValueError, match="primary failure"):
        try:
            raise ValueError("primary failure")
        finally:
            warehouse.teardown_after_execution(dg.build_init_resource_context())
    assert len(attempted) == 2
    assert "fixture cleanup failure" in caplog.text
    assert backend.disconnected


def test_release_cannot_drop_a_published_table():
    warehouse, backend = warehouse_with_outcomes()
    with pytest.raises(s.WarehouseMaterializationError, match="owned scratch"):
        warehouse.release_scratch(ibis.table({"id": "int64"}, name="identities"))
    assert not backend.dropped
