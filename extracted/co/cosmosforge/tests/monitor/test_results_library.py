import json
import sqlite3
import threading
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from cosmosforge.monitor.app import create_app
from cosmosforge.monitor.results import ResultsQuery, read_results
from cosmosforge.monitor.results.evidence import fact, run_provenance
from cosmosforge.monitor.results.index import Collector, initialize

NOW = 1798110000
PASSWORD = "fixture-monitor-password"


def evidence_job(root, version, kind, rewards=(), *, owner="alpha", run_id=None, passed=True):
    run = run_id or f"{owner}-{version}-{kind}"
    base = root / run
    base.mkdir(parents=True)
    version_time = datetime.fromtimestamp(NOW - 1000 + version, timezone.utc).isoformat()
    started = datetime.fromtimestamp(NOW - 500 + version, timezone.utc).isoformat()
    task = "batch/scientific-task"
    record = {"task_id": task, "upload": {"uploaded_at": version_time},
              "task.toml": '[metadata]\ndomain="Physical sciences"\nmethod="Inference"\n[environment]\ncpus=2'}
    (base / "meta.json").write_text(json.dumps({"user": owner, "started_at": started,
                                               "task_provenance": [record]}))
    parts = enumerate(rewards, 1) if rewards else [(1, None)]
    for index, reward in parts:
        job = task if kind != "rollout" else f"@trial-{index}"
        report = ({"checks": [{"name": "rubrics", "ladder_check": {"passed": passed, "failures": {"P0": 0}}}]}
                  if kind != "rollout" else
                  {"n": 1, "trials": [{"index": 1, "reward": reward, "trace": "/recorded",
                                       "agent_usage": {"steps": 12, "input_tokens": 100, "output_tokens": 5}}]})
        name = f"report-{index}.json"
        (base / name).write_text(json.dumps(report))
        yield {"run_id": run, "task_id": job, "owner": owner, "kind": kind, "state": "done", "report_path": name,
               "workload": kind, "has_rubrics": kind == "eval", "rollout_task_id": task if rewards else None,
               "trial_index": str(index) if rewards else None, "trial_total": str(len(rewards)),
               "backend": "k8s", "k8s": "true", "model": "solver", "harness": "agent",
               "claimed_at": datetime.fromtimestamp(NOW - 60, timezone.utc),
               "finished_at": datetime.fromtimestamp(NOW - 25 + version, timezone.utc)}


def collect(root, db, queue_jobs, monkeypatch):
    def completed(_dsn, cursor, cutoff, *, backwards, **_):
        if backwards:
            return []
        return sorted(queue_jobs, key=lambda r: (r["finished_at"], r["run_id"], r["task_id"]))

    monkeypatch.setattr("cosmosforge.monitor.source.completed", completed)
    initialize(db, NOW)
    collector = Collector("unused", root, db, threading.Event())
    collector.collect(NOW, backwards=False)


def test_version_account_rollout_pairing(tmp_path, monkeypatch):
    root = tmp_path / "runs"
    db = tmp_path / "results.sqlite3"
    jobs = [
        *evidence_job(root, 1, "eval"), *evidence_job(root, 1, "rollout", [1, 0]),
        *evidence_job(root, 2, "rollout", [1, 0]),
        *evidence_job(root, 2, "eval", owner="another"),
        *evidence_job(root, 3, "eval"), *evidence_job(root, 3, "rollout", [1, 1]),
        *evidence_job(root, 4, "eval"), *list(evidence_job(root, 4, "rollout", [1, 0]))[:1],
        *evidence_job(root, 5, "eval"), *evidence_job(root, 5, "rollout", [0, 0]),
    ]
    collect(root, db, jobs, monkeypatch)
    data = read_results(db, ResultsQuery())
    assert data["totals"] == {"versions": 6, "ladder_assessed": 5, "ladder_pass": 5,
                              "rollout_assessed": 4, "rollout_pass": 2, "evaluated": 3, "dual": 1}
    (row,) = data["rows"]
    assert row["review"]["run"] == "alpha-1-eval"
    assert row["rollout"]["mean"] == .5
    assert row["rollout"]["trials"][0]["job"] == "@trial-1"
    assert row["domain"] == "Physical sciences"
    assert row["cpus"] == 2
    assert data["distribution"]["samples"] == 1
    assert read_results(db, ResultsQuery(measure="tokens"))["distribution"]["median"] == 105
    assert read_results(db, ResultsQuery(band=5))["matching"] == 1
    assert read_results(db, ResultsQuery(band=4))["matching"] == 0
    assert read_results(db, ResultsQuery(cohort="all", owner="another"))["matching"] == 1
    assert read_results(db, ResultsQuery(cohort="all", search="alpha batch"))["matching"] == 5
    all_rows = read_results(db, ResultsQuery(cohort="all", owner="alpha"))["rows"]
    statuses = {row["rollout"]["status"] for row in all_rows}
    assert statuses == {"mixed", "all_pass", "all_fail", "incomplete"}
    assert read_results(db, ResultsQuery(cohort="all", owner="another"), csv=True).count("\n") == 2


def test_results_routes_authenticated_and_filters_validated(tmp_path, monkeypatch):
    root = tmp_path / "runs"
    collect(root, tmp_path / "results.sqlite3", [*evidence_job(root, 1, "eval")], monkeypatch)
    app = create_app(dsn="unused", root=root, state_dir=tmp_path, password=PASSWORD)
    client = TestClient(app)
    assert client.get("/api/snapshot?view=results").status_code == 401
    auth = ("monitor", PASSWORD)
    html = client.get("/", auth=auth)
    assert "#results" in html.text
    assert "bindResultFilters" in client.get("/assets/dashboard.js", auth=auth).text
    assert ".result-charts" in client.get("/assets/styles.css", auth=auth).text
    assert client.get("/api/snapshot?view=results&band=-1", auth=auth).status_code == 422
    data = client.get("/api/snapshot?view=results&cohort=all", auth=auth)
    assert data.status_code == 200 and data.json()["matching"] == 1
    assert data.headers["cache-control"] == "no-store"
    csv = client.get("/api/snapshot?view=results-csv&cohort=all", auth=auth)
    assert csv.status_code == 200 and "alpha" in csv.text


def test_results_window_scopes_catalog_and_export_after_upgrade(tmp_path, monkeypatch):
    monkeypatch.setattr("cosmosforge.monitor.results.time.time", lambda: NOW)
    db = tmp_path / "results.sqlite3"
    jobs = [*evidence_job(tmp_path, 1, "eval"), *evidence_job(tmp_path, 2, "eval")]
    collect(tmp_path, db, jobs, monkeypatch)
    with sqlite3.connect(db) as conn:
        conn.execute("PRAGMA user_version=0")
        conn.execute("UPDATE cursors SET stamp=? WHERE lane='backfill'", (NOW - 60 * 86400,))
        conn.execute("UPDATE evidence SET finished=? WHERE run='alpha-1-eval'", (NOW - 20 * 86400,))
        conn.execute("UPDATE evidence SET finished=? WHERE run='alpha-2-eval'", (NOW - 55 * 86400,))
    initialize(db, NOW)
    assert read_results(db, ResultsQuery(cohort="all"))["matching"] == 0
    for days, count in [(90, 2), (30, 1), (90, 2)]:
        query = ResultsQuery(cohort="all", days=days)
        data = read_results(db, query)
        assert data["positions"]["backfill"] == NOW - 14 * 86400
        assert data["matching"] == count
        assert read_results(db, query, csv=True).count("\n") == count + 1


def test_fact_refuses_unverified_owner(tmp_path):
    (row,) = evidence_job(tmp_path, 1, "eval")
    provenance = run_provenance(tmp_path, row["run_id"])
    assert fact(tmp_path, {**row, "owner": "different"}, provenance) is None


def test_workbench_trace_intervals_and_relationships(tmp_path, monkeypatch):
    root = tmp_path / "runs"
    db = tmp_path / "results.sqlite3"
    collect(root, db, [*evidence_job(root, 1, "eval"), *evidence_job(root, 1, "rollout", [1, 0])], monkeypatch)
    traces = read_results(db, ResultsQuery(tab="traces"))
    assert traces["analysis"]["bins"][1] == {"low": 10, "high": 25, "n": 2, "wins": 1, "graded": 2}
    assert traces["analysis"]["breakdown"][0]["median"] == 12
    assert read_results(db, ResultsQuery(tab="traces", unit="task"))["analysis"]["bins"][1]["n"] == 1
    assert read_results(db, ResultsQuery(tab="browse", measure="steps", band=1, outcome="other"))["matching"] == 1
    assert read_results(db, ResultsQuery(tab="browse", measure="steps", band=0))["matching"] == 0
    relation = read_results(db, ResultsQuery(tab="relation"))
    assert relation["analysis"]["points"] == [(12, 105), (12, 105)]
    assert relation["analysis"]["fit"] == {}
    cross = read_results(db, ResultsQuery(tab="relation", mode="cross"))
    assert cross["analysis"]["columns"] == ["Physical sciences"]
    assert cross["analysis"]["rows"][0]["cells"][0]["dual"] == 1
    quality = read_results(db, ResultsQuery(tab="quality"))
    assert quality["analysis"]["overall"]["tiers"]["P0"] == [1, 1]


def test_relationship_rank_statistics():
    from cosmosforge.monitor.results.analysis import regression

    reverse = regression([(1, 10), (2, 5), (2, 5), (3, 0)])
    assert reverse["r"] == reverse["spearman"] == reverse["kendall"] == -1
    assert reverse["r2"] == 1
    assert reverse["slope"] == -5
    assert reverse["rmse"] == 0


def test_supplier_batches_preserve_attribution_and_split_account_totals():
    from cosmosforge.monitor.results.analysis import analytics
    from cosmosforge.monitor.results.view import select

    def row(owner, folder):
        return dict(owner=owner, folder=folder, review=None, rollout=None,
                    evaluated=False, dual=False)

    rows = [row("jiangdazhi", "sci-kimi-2026-12-17"), row("jiangdazhi", "sci-kimi-replay-0834"),
            row("another", "sci-kimi-2026-12-17"), row("jiangdazhi", "data-company-02-sci-kimi"),
            row("jiangdazhi", "tb-sci-aerospace-00")]
    stats = analytics(rows, rows, "accounts", "mean", "owner", "trial", "steps", "tokens", "pair", "owner")
    assert stats["overall"]["versions"] == 5
    assert {account["value"]: account["versions"] for account in stats["accounts"]} == {"jiangdazhi": 2, "another": 1}
    assert {batch["value"]: batch["owner"] for batch in stats["supplier_batches"]} == {
        "sci-kimi-2026-12-17": "jiangdazhi", "data-company-02-sci-kimi": "jiangdazhi"}
    assert list(select(rows, {"folder": "sci-kimi-2026-12-17"}, "all", "", source="supplier")) == rows[:1]
    assert list(select(rows, {"owner": "jiangdazhi"}, "all", "", source="account")) == [rows[1], rows[4]]
