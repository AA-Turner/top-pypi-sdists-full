from cosmosforge.server import catalog, store


def test_catalog_refreshes_new_run_metadata_and_removals(tmp_path, monkeypatch):
    monkeypatch.setattr(store.config, "RUNS_DIR", tmp_path)
    run = tmp_path / "run-example"
    run.mkdir()
    assert list(catalog.associations("alice")) == []

    store.save_run_meta("run-example", {"user": "alice", "task_ids": ["batch/a"]})
    expected = [("run-example", "review_count", frozenset({"batch/a"}))]
    assert list(catalog.associations("alice")) == expected
    assert list(catalog.associations("bob")) == []

    store.update_run_meta("run-example", storage_state="archived")
    assert list(catalog.associations("alice")) == expected
    assert list(store.owner_runs("alice"))[0][1]["storage_state"] == "archived"
    run.rename(tmp_path.parent / f"{tmp_path.name}-removed")
    assert list(catalog.associations("alice")) == []
