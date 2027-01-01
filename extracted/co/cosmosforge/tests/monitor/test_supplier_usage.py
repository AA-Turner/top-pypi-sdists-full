import csv
import sqlite3
from datetime import datetime

import pytest

from cosmosforge.monitor.history import History, trends
from cosmosforge.monitor.usage.supplier import replace_snapshot

STAMP = "2026-12-22T02:00:00+08:00"
NOW = datetime.fromisoformat(STAMP).timestamp() + 1800
IMPORTED = "run-08bd23bb8cf1"
MODEL = "kimi-k3.1-pro"


def snapshot(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["batch", "task", "trial", "finished_at", "model",
                         "input_tokens", "cached_input_tokens", "output_tokens"])
        writer.writerows(rows)
    return path


def rollout(run, backend):
    return (run, NOW - 1800, "rollout", "rollout", None, None,
            100, 0, 0, 0.0013, run, "task", "owner", backend, MODEL, "claude-code", None)


def test_usage_sources_keep_vendor_archives_out_of_online_totals(tmp_path):
    database = tmp_path / "history.sqlite3"
    store = History(database)
    with store.db:
        store.db.executemany("INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
            rollout(IMPORTED, "imported"), rollout("local", "k8s"), rollout("another", "imported"),
            ("imported job", NOW - 1800, "rollout", "job", "passed", None,
             None, None, None, None, IMPORTED, "task", "owner", "imported", MODEL, "claude-code", None),
        ])
    store.db.close()
    path = snapshot(tmp_path / "supplier.csv", [
        ("batch1", "task", "1", STAMP, MODEL, 100, 0, 0),
        ("batch2", "task", "1", STAMP, MODEL, 500, 100, 30),
        ("batch2", "task", "2", STAMP, "unknown-model", 1, "", ""),
        ("old", "task", "1", "2026-12-20T02:00:00+08:00", MODEL, 10000, 0, 1),
    ])
    assert replace_snapshot(database, path, [IMPORTED]) == 4
    assert replace_snapshot(database, path, [IMPORTED]) == 4

    series = trends(database, 6, NOW)["series"]
    online = next(row for row in series if row["kind"] == "rollout" and row["usage_source"] == "cosmosforge")
    supplier = next(row for row in series if row["model_name"] == MODEL and row["usage_source"] == "supplier")
    unknown = next(row for row in series if row["model_name"] == "unknown-model")
    assert online["count"] == supplier["count"] == 2
    assert online["cost"] == pytest.approx(0.0026)
    assert supplier["cost"] == pytest.approx(0.00867)
    assert unknown["cost"] is None and unknown["priced"] == 0 and unknown["observed"] == 0
    assert sum(row["count"] for row in series if row["kind"] == "job") == 1
    account = trends(database, 6, NOW, "owner")["series"]
    assert all(row["usage_source"] == "cosmosforge" for row in account)
    assert next(row for row in account if row["kind"] == "rollout")["count"] == 2


def test_snapshot_rejects_bad_data_without_losing_current_archive(tmp_path):
    database = tmp_path / "history.sqlite3"
    History(database).db.close()
    path = tmp_path / "supplier.csv"
    valid = ("batch", "task", "1", STAMP, MODEL, 100, 20, 12)
    replace_snapshot(database, snapshot(path, [valid]), [IMPORTED])
    with pytest.raises(ValueError, match="Cached input exceeds input"):
        replace_snapshot(database, snapshot(path, [(*valid[:5], 10, 20, 12)]))
    with pytest.raises(sqlite3.IntegrityError):
        replace_snapshot(database, snapshot(path, [valid, valid]))
    assert next(row for row in trends(database, 6, NOW)["series"]
                if row["usage_source"] == "supplier")["count"] == 1
