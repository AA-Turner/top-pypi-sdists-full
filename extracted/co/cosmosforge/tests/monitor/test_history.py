from datetime import datetime, timezone
import json
import sqlite3

from cosmosforge.monitor import history


def test_archived_usage_recovers_original_time_and_deduplicates_retries(tmp_path):
    row = dict(run_id="run", task_id="@trial-1", rollout_task_id="task", kind="rollout",
               owner="alice", backend="k8s", model="deepseek-flash", harness="agent",
               state="done", passed=True, attempt_id=None, report_path="report.json",
               finished_at=datetime(2026, 12, 3, 1, tzinfo=timezone.utc))
    run = tmp_path / "run"
    (run / "core").mkdir(parents=True)
    trial = "harbor/@trial-1/attempt/cosmosforge-rollout/demo/result.json"
    stats = dict(trial_name="demo", id="first", finished_at="2026-12-02T12:00:00Z",
                 agent_result=dict(n_input_tokens=100, n_cache_tokens=20, n_output_tokens=15))
    records = [
        dict(source_path=trial, result=stats),
        dict(source_path=trial.replace("demo/", "second/"), result=dict(stats, id="retry")),
        dict(source_path=trial.replace("@trial-1/", "@trial-10/"), result=dict(stats, id="other")),
        dict(source_path="harbor/@trial-1/../bad/result.json", result=dict(stats, id="invalid")),
    ]
    (run / "core/trial-records.json").write_text(json.dumps(records))
    trace = str((run / trial).parent / "agent/trajectory.json")
    usage = dict(input_tokens=200, output_tokens=30, cached_input_tokens=50)
    (run / "report.json").write_text(json.dumps({"trials": [{"trace": trace, "agent_usage": usage}]}))
    facts = list(history.History.job_facts(tmp_path, row, "job"))
    assert [f[0] for f in facts] == ["job", "trial:first", "trial:retry"]
    assert facts[1][1] == datetime(2026, 12, 2, 12, tzinfo=timezone.utc).timestamp()
    assert facts[1][6:9] == (200, 50, 30)
    assert facts[2][6:9] == (100, 20, 15)
    assert all(f[9] > 0 for f in facts[1:])
    (run / trial).parent.mkdir(parents=True)
    (run / trial).write_text(json.dumps(stats))
    assert list(history.History.job_facts(tmp_path, row, "job")) == facts


def test_extended_history_replays_pruned_period_once(tmp_path, monkeypatch):
    now = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
    stamp = now.timestamp()
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    with store.db:
        store.save_cursor("tail", (stamp - 20, "active", "task"))
        store.save_cursor("backfill", (stamp - 40 * history.DAY, "", ""))
    finished = stamp - 25 * history.DAY

    def completed(dsn, cursor, cutoff, *, backwards, limit):
        assert backwards and cutoff.timestamp() <= stamp - 90 * history.DAY
        assert cutoff.timestamp() < finished < cursor[0].timestamp()
        return [{"finished_at": datetime.fromtimestamp(finished, timezone.utc), "run_id": "r", "task_id": "t"}]

    monkeypatch.setattr(history.source, "completed", completed)
    monkeypatch.setattr(store, "job_facts", lambda *args: [(args[-1], finished, "review", "job", *([None] * 13))])
    assert store.collect("unused", tmp_path, now, backwards=True)
    store.prune(stamp)
    store.db.close()
    reopened = history.History(path)
    assert not reopened.collect("unused", tmp_path, now, backwards=True)
    assert reopened.cursor("tail") == (stamp - 20, "active", "task")
    assert reopened.db.execute("SELECT count(*) FROM facts").fetchone()[0] == 1
    reopened.db.close()


def test_long_windows_include_old_jobs_and_error_details(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from cosmosforge.monitor.app import create_app

    now = int(datetime(2026, 12, 27, 12, tzinfo=timezone.utc).timestamp())
    monkeypatch.setattr("cosmosforge.monitor.app.time.time", lambda: now)
    store = history.History(tmp_path / "history.sqlite3")
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id,stamp,owner,workload,kind,error,run_id)
            VALUES (?,?,'alice','review','job','Build','run')
        """, [(str(days), now - days * history.DAY) for days in (20, 90, 91)])
    store.db.close()
    app = create_app(dsn="unused", root=tmp_path, state_dir=tmp_path, password="test")
    client = TestClient(app)
    client.auth = ("monitor", "test")
    assert not client.get("/api/trends?hours=336").json()["series"]
    assert len(client.get("/api/trends?hours=720").json()["series"]) == 1
    data = client.get("/api/trends?hours=2160").json()
    assert data["bucket_seconds"] == history.DAY
    assert len(data["series"]) == 2
    assert all((r["bucket"] + 8 * 3600) % history.DAY == 0 for r in data["series"])
    params = {"owner": "alice", "since": data["since"], "until": now}
    assert len(client.get("/api/trends", params=params).json()["recent_errors"]) == 2
    assert client.get("/api/trends", params={**params, "view": "account-errors"}).json()["count"] == 2
    assert client.get("/api/trends?hours=2161").status_code == 422
    params["since"] -= 1
    assert client.get("/api/trends", params=params).status_code == 422


def test_full_overlap_page_advances_past_previous_boundary(tmp_path, monkeypatch):
    store = history.History(tmp_path / "history.sqlite3")
    now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    boundary = now.timestamp() - 3600
    store.initialize(now)
    rows = [
        {"finished_at": datetime.fromtimestamp(boundary - 60, timezone.utc),
         "run_id": "run", "task_id": f"task-{i:04d}"}
        for i in range(701)
    ]
    rows.append({"finished_at": datetime.fromtimestamp(boundary + 60, timezone.utc),
                 "run_id": "run", "task_id": "new-task"})
    visited = []

    def completed(dsn, cursor, cutoff, *, backwards, limit):
        return [row for row in rows
                if cursor < (row["finished_at"], row["run_id"], row["task_id"])
                and row["finished_at"] <= cutoff][:limit]

    def facts(root, row, identity):
        visited.append(row["task_id"])
        return []

    monkeypatch.setattr(history.source, "completed", completed)
    monkeypatch.setattr(store, "job_facts", facts)
    try:
        for _ in range(3):
            store.collect("unused", tmp_path, now)
        assert len(visited) == len(rows)
        assert len(set(visited)) == len(rows)
        assert store.cursor("tail") == (now.timestamp() - 20, "", "")
    finally:
        store.db.close()


def test_existing_history_adds_error_origin_column(tmp_path):
    path = tmp_path / "history.sqlite3"
    db = sqlite3.connect(path)
    db.execute("""
        CREATE TABLE facts (
            id TEXT PRIMARY KEY, stamp REAL NOT NULL, workload TEXT NOT NULL,
            kind TEXT NOT NULL, outcome TEXT, error TEXT, input INTEGER,
            cached INTEGER, output INTEGER, cost REAL, run_id TEXT, task_id TEXT,
            owner TEXT, backend TEXT, model TEXT, harness TEXT
        )
    """)
    db.execute("INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               ("job", 1, "review", "job", "error", "Build / setup",
                None, None, None, None, "run", "task", "owner", "k8s", "model", "codex"))
    db.commit()
    db.close()

    store = history.History(path)
    try:
        row = store.db.execute("SELECT error_origin FROM facts WHERE id='job'").fetchone()
        assert row["error_origin"] == "unresolved"
    finally:
        store.db.close()


def test_job_facts_include_origin_for_new_errors(tmp_path):
    row = {
        "finished_at": datetime(2026, 12, 8, 12, tzinfo=timezone.utc),
        "state": "error", "error": "worker unavailable", "attempt_id": None,
        "kind": "eval", "backend": "k8s", "k8s": "true", "rollout_task_id": None,
        "owner": "owner", "run_id": "run", "task_id": "task",
        "model": "model", "harness": "codex",
    }
    facts = list(history.History.job_facts(tmp_path, row, "job"))

    assert len(facts[0]) == 17
    assert facts[0][-1] == "unresolved"


def test_trends_return_error_origin_series(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    stamp = datetime(2026, 12, 8, 12, tzinfo=timezone.utc).timestamp()
    with store.db:
        store.db.executemany("INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
            ("complete", stamp, "review", "job", "done", None,
             None, None, None, None, "run", "complete-task", "owner", "k8s", "model", "codex", None),
            ("user-error", stamp, "review", "job", "error", "Build / setup",
             None, None, None, None, "run", "user-task", "owner", "k8s", "model", "codex", "user"),
            ("platform-error", stamp, "review", "job", "error", "Pod / container",
             None, None, None, None, "run", "platform-task", "owner", "k8s", "model", "codex", "cosmosforge"),
        ])
        store.db.executemany("INSERT INTO collection VALUES (?,?,?,?)", [
            ("tail", stamp + 1, "", ""), ("backfill", stamp - 1, "", ""),
        ])
    store.db.close()

    result = history.trends(path, 6, stamp + 1)

    assert sum(row["count"] for row in result["error_origin_series"]
               if row["error_origin"] == "user") == 1
    assert sum(row["count"] for row in result["error_origin_series"]
               if row["error_origin"] == "cosmosforge") == 1


def test_recent_errors_limit_applies_after_origin_and_time_filters(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    now = 10000
    rows = [(f"job-{n}", n, "user" if n < 51 else "cosmosforge") for n in range(102)]
    rows.extend([("outside-window", -1, "user"), ("future", 3600, "cosmosforge")])
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id, stamp, workload, kind, task_id, error, error_origin)
            VALUES (?, ?, 'rollout', 'job', ?, 'error', ?)
        """, [(name, now - 3600 + offset, name, origin) for name, offset, origin in rows])
    store.db.close()

    result = history.trends(path, 1, now)
    recent = result["recent_errors_by_origin"]
    assert [row["task_id"] for row in recent["user"]] == [f"job-{n}" for n in range(50, 0, -1)]
    assert [row["task_id"] for row in recent["cosmosforge"]] == [f"job-{n}" for n in range(101, 51, -1)]
    assert result["recent_errors"] == recent["cosmosforge"]
    assert history.trends(path, 1, now + 7200)["recent_errors_by_origin"] == {
        "user": [], "cosmosforge": [], "unresolved": [],
    }


def test_host_trends_use_disk_minimum_and_keep_unsampled_metrics_empty(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    now = 18000
    with store.db:
        store.db.execute("""
            INSERT INTO host_samples (stamp, root_free, data_free, maintenance)
            VALUES (?, 110, 220, 1)
        """, (now - 800,))
    store.db.close()

    for stamp, cpu, free in ((now - 250, 20, 90), (now - 220, 40, 100)):
        history.History.record_host_sample(path, {
            "cpu_percent": cpu, "memory": {"used_percent": 50},
            "disks": {"/": {"available_bytes": free}, "/data": {"available_bytes": free + 100}},
        }, stamp)

    imported, live = history.trends(path, 1, now)["host_series"]
    assert (imported["root_free"], imported["data_free"], imported["maintenance_samples"]) == (110, 220, 1)
    assert imported["cpu"] is None and imported["memory"] is None
    assert (live["root_free"], live["data_free"], live["cpu"], live["memory"]) == (90, 190, 30, 50)
    assert live["root_free_samples"] == live["cpu_samples"] == 2


def test_drilldown_limits_after_workload_origin_category_and_bucket(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    rows = [(str(i), 150 + i, "review", "user", "Build") for i in range(60)]
    rows.extend([
        ("match", 100, "rollout", "user", "Build"),
        ("before", 99, "rollout", "user", "Build"),
        ("after", 210, "rollout", "user", "Build"),
        ("origin", 110, "rollout", "unresolved", "Build"),
        ("category", 120, "rollout", "user", "Setup"),
    ])
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id, stamp, workload, error_origin, error, task_id, kind)
            VALUES (?,?,?,?,?,?,'job')
        """, [(*row, row[0]) for row in rows])
    store.db.close()
    assert len(history.matching_errors(path, 100, 210)) == 50
    matches = history.matching_errors(path, 100, 210, "rollout", "user", "Build")
    assert [row["task_id"] for row in matches] == ["match"]


def test_owner_scope_applies_to_jobs_usage_and_error_drilldown(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id, owner, stamp, workload, kind, error, error_origin, cost, outcome)
            VALUES (?,?,8000,'review',?,?,?,?,?)
        """, [
            ("alice", "alice", "job", "Build / setup", "unresolved", None, "error"),
            ("bob", "bob", "job", "Registry login", "cosmosforge", None, "error"),
            ("a-trial", "alice", "rubrics", None, None, 3, None),
            ("b-trial", "bob", "rubrics", None, None, 9, None),
        ])
    store.db.close()
    result = history.trends(path, 1, 9000, "alice")
    assert {row["owner"] for row in result["owners"]} == {"alice", "bob"}
    assert sum(row["cost"] or 0 for row in result["series"]) == 3
    for key in ("errors", "error_series", "error_origin_series", "recent_errors"):
        assert [row["error"] for row in result[key]] == ["Build / setup"]
    assert not result["recent_errors_by_origin"]["cosmosforge"]
    assert [row["owner"] for row in history.matching_errors(path, 5400, 9000, owner="alice")] == ["alice"]


def test_user_side_breakdown_counts_jobs_and_distinct_runs_before_owner_filter(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id, stamp, owner, workload, kind, run_id, error, error_origin)
            VALUES (?, ?, ?, ?, 'job', ?, ?, ?)
        """, [
            ("a", 8100, "alpha", "rollout", "one", "Build", "user"),
            ("b", 8200, "alpha", "rollout", "one", "Build", "user"),
            ("c", 8300, "alpha", "rollout", "two", "Image", "cosmosforge"),
            ("d", 8400, "beta", "review", "three", "Setup", "user"),
            ("e", 8500, None, "review", "four", "Setup", "user"),
            ("f", 9000, "beta", "review", "five", "Setup", "user"),
        ])
    store.db.close()
    data = history.trends(path, 1, 9000, "alpha")
    assert {(r["owner"], r["workload"], r["error"], r["count"]) for r in data["user_errors"]} == {
        ("alpha", "rollout", "Build", 2), ("beta", "review", "Setup", 1), (None, "review", "Setup", 1),
    }
    assert next(r for r in data["owners"] if r["owner"] == "alpha")["user_runs"] == 1


def test_account_error_pages_keep_category_totals_and_filter_before_paging(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    with store.db:
        store.db.executemany("""
            INSERT INTO facts (id, stamp, owner, workload, kind, run_id, task_id, error, error_origin)
            VALUES (?, ?, ?, 'review', 'job', ?, 'task-42', ?, ?)
        """, [(str(i), 8000+i, "alice", "run-A", "Setup", "user") for i in range(28)] + [
            ("other", 8100, "alice", "run-B", "Dependency", "user"),
            ("platform", 8200, "alice", "run-C", "Image", "cosmosforge"),
            ("neighbor", 8300, "bob", "run-A", "Setup", "user"),
            ("future", 9000, "alice", "run-A", "Setup", "user"),
        ])
    store.db.close()
    args = (path, 7000, 9000, "alice", "review", "user")
    page = history.account_errors(*args, category="Setup")
    assert page["count"] == 28 and page["runs"] == 1 and page["next"] == 25
    assert [r["count"] for r in page["categories"]] == [28, 1]
    last = history.account_errors(*args, category="Setup", offset=page["next"])
    assert [r["stamp"] for r in last["rows"]] == [8002, 8001, 8000]
    assert last["next"] is None
    assert history.account_errors(*args, search="RUN-b")["count"] == 1
    assert history.account_errors(*args, search="task-42")["count"] == 29
    assert history.account_errors(*args, search="%")["count"] == 0


def test_queue_peaks_use_simultaneous_counts_and_distinguish_empty_from_missing(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)

    def job(owner, workload, count):
        return dict(owner=owner, workload=workload, count=count, state="queued")

    store.record_queue_sample(path, [job("a", "review", 8)], 601)
    store.record_queue_sample(path, [job("b", "rollout", 6),
                                     dict(job("a", "review", 2), state="running")], 630)
    store.record_queue_sample(path, [], 722)
    rows = history.queue_series(store.db, 600, 780, 60, None)
    first, last = [row for row in rows if row["scope"] == "all"]
    assert (first["pending"], first["pending_peak"], first["running"]) == (6, 8, 2)
    assert last["bucket"] == 720 and last["pending"] == 0
    scoped = history.queue_series(store.db, 600, 780, 60, "a")
    assert next(row for row in scoped if row["scope"] == "all")["pending"] == 0
    store.db.close()


def test_tbs_history_counts_mixed_check_job_once_and_prices_trials_separately(tmp_path, monkeypatch):
    row = dict(finished_at=datetime(2026, 12, 8, 12, tzinfo=timezone.utc),
               state="done", passed=True, kind="eval", workload="tbs-analyze",
               backend="k8s", rollout_task_id=None, owner="owner", run_id="run",
               task_id="task", model="deepseek-flash", harness="codex")
    common = dict(history.artifacts.dimensions(row), finished_at=row["finished_at"].timestamp(),
                  input_tokens=100, cached_input_tokens=0, output_tokens=50, error=None)
    monkeypatch.setattr(history.artifacts, "trials", lambda *_: [
        dict(common, id="tbs", kind="tbs-analyze"),
        dict(common, id="review", kind="rubrics", workload="review"),
    ])
    facts = list(history.History.job_facts(tmp_path, row, "job"))
    assert [(fact[2], fact[3]) for fact in facts] == [
        ("tbs-analyze", "job"), ("tbs-analyze", "tbs-analyze"), ("review", "rubrics"),
    ]
    assert all(fact[9] > 0 for fact in facts[1:])


def test_tbs_queue_scope_contributes_to_all_workloads(tmp_path):
    path = tmp_path / "history.sqlite3"
    store = history.History(path)
    store.record_queue_sample(path, [
        dict(owner="a", workload="tbs-analyze", count=3, state="running"),
        dict(owner="a", workload="trace-audit", count=5, state="running"),
        dict(owner="a", workload="review", count=2, state="running"),
        dict(owner="b", workload="rollout", count=4, state="running"),
    ], 601)
    assert {row["scope"]: row["running"] for row in history.queue_series(
        store.db, 600, 660, 60, None
    )} == {"review": 2, "rollout": 4, "tbs-analyze": 3, "trace-audit": 5, "all": 14}
    store.db.close()


def test_history_and_results_share_replay_boundary_but_keep_distinct_windows(monkeypatch):
    queries = []

    def completed(dsn, cursor, cutoff, **options):
        queries.append((cursor[0].timestamp(), cursor[1:], cutoff.timestamp(), options))
        return []

    monkeypatch.setattr(history.source, "completed", completed)
    now = history.HISTORY_SECONDS + 1000
    for results in (False, True):
        limit = 350 if results else 650
        options = dict(backwards=True, results=results, limit=limit)
        assert history.completed_page("db", (880, "", ""), now, **options) is None
        assert not queries
        history.completed_page("db", (881, "run", "job"), now, **options)
        stamp, key, cutoff, actual = queries.pop()
        assert (stamp, key) == (881, ("run", "job"))
        assert cutoff == (820 if results else 880)
        assert actual.get("results", False) == results and actual["limit"] == limit
        for key, expected in [(("", ""), 780), (("run", "job"), 900)]:
            history.completed_page("db", (900, *key), now, backwards=False, results=results, limit=350)
            assert queries.pop()[:3] == (expected, key, now - 20)


def test_partial_attempt_usage_and_backfill(tmp_path):
    from cosmosforge.monitor.usage.backfill import backfill

    run = tmp_path / "run"
    (run / "reports").mkdir(parents=True)
    attempts = []
    store = history.History(tmp_path / "history.sqlite3")
    for index in range(2):
        trial = run / "harbor" / "job" / "attempt" / f"cosmosforge-rollout-{index}" / "trial"
        trial.mkdir(parents=True)
        (trial / "result.json").write_text(json.dumps(dict(id=str(index), trial_name="trial",
                                                         finished_at="2026-12-29T01:00:00Z")))
        attempts.append(dict(trace=None, partial_trace=str(trial / "agent/claude-code.partial.jsonl"),
                             agent_usage=dict(input_tokens=100, cached_input_tokens=40,
                                              output_tokens=index, partial=True)))
        store.db.execute("INSERT INTO facts(id,run_id,stamp,kind,workload,model) VALUES(?,?,?,?,?,?)",
                         (f"trial:{index}", "run", 1798506000, "rollout", "rollout", "deepseek-flash"))
    store.db.commit()
    report = run / "reports/000000.json"
    report.write_text(json.dumps(dict(trials=[dict(attempts=attempts, **attempts[-1])])))
    row = dict(run_id="run", task_id="job", rollout_task_id="task", kind="rollout",
               owner="alice", backend="k8s", model="deepseek-flash", harness="claude-code",
               state="done", passed=True, attempt_id=None, report_path="reports/000000.json",
               finished_at=datetime(2026, 12, 29, 1, tzinfo=timezone.utc))
    facts = list(history.History.job_facts(tmp_path, row, "job"))[1:]
    assert sorted(f[6:9] for f in facts) == [(100, 40, 0), (100, 40, 1)]
    preview = backfill(store.db, tmp_path)
    assert preview == (2, sum(f[9] for f in facts))
    assert backfill(store.db, tmp_path, apply=True) == preview
    assert backfill(store.db, tmp_path, apply=True) == (0, 0)
    store.db.close()
