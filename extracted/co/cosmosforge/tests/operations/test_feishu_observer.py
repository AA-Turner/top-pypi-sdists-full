import json
import sqlite3
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

from deploy.feishu_ops import audit, observe, query


def test_replay_preserves_ties_and_handles_restart_and_late_completion(tmp_path):
    source = tmp_path / "monitor.sqlite3"
    target = tmp_path / "observer.db"
    with sqlite3.connect(source) as src:
        src.executescript("""CREATE TABLE collection(name TEXT,stamp REAL);
          INSERT INTO collection VALUES ('tail',9990);
          CREATE TABLE facts(id TEXT PRIMARY KEY,stamp REAL,run_id TEXT,workload TEXT,
          outcome TEXT,error_origin TEXT,error TEXT,kind TEXT);""")
        src.executemany(
            "INSERT INTO facts VALUES(?,9950,'r','review','error','user','Build','job')",
            [(str(i),) for i in range(223)],
        )
    db = observe.initialize(target)
    with db:
        observe.replay(db, 10020, source)
    assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 100
    assert observe.get(db, "complete") is None
    db.close()
    db = observe.initialize(target)
    for _ in range(2):
        observe.replay(db, 10020, source)
    assert observe.get(db, "complete") == 9990
    with sqlite3.connect(source) as src:
        src.execute(
            "INSERT INTO facts VALUES('late',9920,'r','review','passed',NULL,NULL,'job')"
        )
        src.execute("UPDATE collection SET stamp=10010")
    for _ in range(3):
        observe.replay(db, 10040, source)
    assert observe.get(db, "complete") == 10010
    assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 224
    db.close()


def test_verified_rotation_and_restore_after_corruption(tmp_path, monkeypatch):
    monkeypatch.setattr(
        audit.shutil, "disk_usage", lambda _: SimpleNamespace(free=200_000_000_000)
    )
    live = tmp_path / "observer.db"
    with closing(observe.initialize(live)) as conn:
        for i in range(3):
            with conn:
                observe.put(
                    conn,
                    "snapshot",
                    {"schema": 1, "failed": [], "times": {"queue": time.time()}},
                )
                observe.put(conn, "generation", i)
                conn.execute("INSERT INTO polls(t,ok) VALUES(?,1)", (i,))
                if i == 2:
                    conn.execute("INSERT INTO incidents VALUES('worker',1,2,3,0,1)")
            name = audit.backup_observer(tmp_path)
            assert name.endswith(".backup")
    copies = list(tmp_path.glob("*.backup"))
    assert len(copies) == 2
    before = {p: p.read_bytes() for p in copies}
    live.write_bytes(b"corrupted database")
    assert "不可用" in query.query("alerts", path=live)
    with pytest.raises(sqlite3.DatabaseError):
        audit.backup_observer(tmp_path)
    assert all(p.read_bytes() == data for p, data in before.items())
    live.write_bytes((tmp_path / name).read_bytes())
    assert "接单 Worker" in query.query("alerts", path=live)
    with closing(observe.initialize(live)) as conn:
        assert observe.get(conn, "generation") == 2
    monkeypatch.setattr(audit.shutil, "disk_usage", lambda _: SimpleNamespace(free=1))
    assert audit.backup_observer(tmp_path) == "paused-pressure"


def test_queued_run_outside_live_sample_and_oversized_snapshot(tmp_path):
    path = tmp_path / "observer.db"
    waiting = {
        "owner": "private-owner",
        "run_id": "run-abc",
        "workload": "rollout",
        "queued": 3,
        "running": 0,
        "waiting_since": time.time() - 600,
        "log": "never show",
    }
    jobs = [{"task_id": "大" * 100, "run_id": "run-other"}] * 150
    snapshot = observe.bounded_lists(
        {
            "schema": 1,
            "jobs": jobs,
            "truncated": False,
            "times": {"queue": time.time()},
            "failed": [],
        },
        {"runs": [waiting] + [dict(waiting, run_id=f"run-{i}") for i in range(999)]},
    )
    assert len(json.dumps(snapshot).encode()) <= 128 * 1024
    assert snapshot["runs_truncated"] and snapshot["truncated"]
    assert snapshot["jobs"] and "log" not in snapshot["runs"][0]
    with closing(observe.initialize(path)) as db, db:
        observe.put(db, "snapshot", snapshot)
        db.execute("INSERT INTO polls(t,ok) VALUES(?,1)", (time.time(),))
    assert "仍在排队" in query.query("run-abc", True, path)
    assert "排队 3" in query.query("队列", True, path)
    second = query.query("queue 2", True, path)
    assert "run-4" in second and "run-8" in second and "run-9" not in second
    assert "run-9" in query.query("queue 3", True, path)
    for command in ("队列", "queue 2", "run-abc"):
        assert "private-owner" not in query.query(command, False, path)


def test_recovery_uses_distinct_samples_and_independent_probe():
    with closing(observe.initialize(":memory:")) as db:
        observe.record(
            db, {"root-critical", "ingress"}, 100, True, {"host": 100, "ingress": 100}
        )
        observe.record(db, {"ingress"}, 145, False, {"ingress": 145})
        assert db.execute(
            "SELECT opened FROM incidents WHERE code='ingress'"
        ).fetchone() == (None,)
        observe.record(db, {"ingress"}, 160, False, {"ingress": 160})
        assert db.execute(
            "SELECT opened FROM incidents WHERE code='ingress'"
        ).fetchone() == (160,)
        for t in (175, 190, 205):
            observe.record(db, set(), t, True, {"host": 175, "ingress": t})
        assert db.execute("SELECT code,clear FROM incidents").fetchall() == [
            ("root-critical", 1)
        ]
        observe.record(db, {"stale-host"}, 240, False, {"ingress": 240})
        for t in (250, 280):
            observe.record(db, set(), t, True, {"host": t, "ingress": t})
        assert db.execute("SELECT count(*) FROM incidents").fetchone() == (2,)
        observe.record(db, set(), 310, True, {"host": 310, "ingress": 310})
        assert not db.execute("SELECT code FROM incidents").fetchall()


def test_failure_dedup_and_recovery():
    db = observe.initialize(":memory:")
    for i in range(10000):
        observe.record(db, {"worker"}, i, True)
    assert db.execute("SELECT opened,strikes FROM incidents").fetchall() == [
        (60, 10000)
    ]
    observe.record(db, set(), 10000, False)
    for i in range(2):
        observe.record(db, set(), 10001 + i, True)
    assert db.execute("SELECT count(*) FROM incidents").fetchone()[0] == 1
    observe.record(db, set(), 10003, True)
    assert db.execute("SELECT count(*) FROM incidents").fetchone()[0] == 0


def test_comparison_requires_both_windows_on_serving_release(tmp_path):
    path = tmp_path / "comparison.json"
    assert audit.comparison_summary(path, "a")["state"] == "missing"
    baseline = {
        "observer": False,
        "duration": 3600,
        "requests": 7200,
        "api_p95_ms": 10,
        "pg_cpu_s": 1,
    }
    data = {
        "release": "a",
        "passed": True,
        "seconds_per_window": 3600,
        "windows": [baseline],
    }
    path.write_text(json.dumps(data))
    assert audit.comparison_summary(path, "a")["state"] == "incomplete"
    data["windows"].append({**baseline, "observer": True, "pg_cpu_s": 1.1})
    path.write_text(json.dumps(data))
    assert audit.comparison_summary(path, "a")["failed_metrics"] == ["pg_cpu_s"]
    assert audit.comparison_summary(path, "b")["state"] == "unmatched-release"
    data["windows"][1]["pg_cpu_s"] = 1.02
    path.write_text(json.dumps(data))
    assert audit.comparison_summary(path, "a")["state"] == "passed"
    data["windows"][1]["duration"] = 5
    path.write_text(json.dumps(data))
    assert audit.comparison_summary(path, "a")["state"] == "invalid"


def test_audit_detects_monitor_outages_at_day_boundaries_and_midday():
    from contextlib import closing

    from deploy.feishu_ops.audit import coverage

    with closing(observe.initialize(":memory:")) as db:
        assert not coverage(db, 86400)["observed_24h"]
        db.executemany(
            "INSERT INTO polls(t,ok,age,errors) VALUES(?,1,7,'[]')",
            [(t,) for t in range(-15, 86500, 15)],
        )
        assert coverage(db, 86400)["observed_24h"]
        for lo, hi in [(0, 120), (600, 720), (86280, 86400)]:
            db.execute("UPDATE polls SET ok=0 WHERE t>=? AND t<?", (lo, hi))
            result = coverage(db, 86400)
            assert not result["observed_24h"]
            assert result["longest_gap_s"] >= 120
            assert result["last_day_success"] == 5752
            db.execute("UPDATE polls SET ok=1")
        db.execute("UPDATE polls SET age=75 WHERE t=615")
        assert coverage(db, 86400)["last_day_stale"] == 1


def test_drain_unknown_stale_and_low_disk():
    v = {
        "times": {s: 500 for s in observe.SOURCES},
        "failed": [],
        "database": "Ready",
        "leases": 0,
        "versions": {"reader": ["1"], "writer": ["1"], "worker": ["1"]},
        "free": {"/": 140e9, "/data": 300e9},
        "ram": 8e9,
        "through": 480,
    }
    assert not observe.problems(v, 501)
    v["versions"]["worker"] = []
    v["free"]["/"] = 99e9
    assert observe.problems(v, 501) == {"worker", "root-critical"}
    assert "worker" not in observe.problems(v, 601)
    assert "stale-host" in observe.problems(v, 601)


def test_query_scope_stale_and_hourly(tmp_path):
    path = tmp_path / "test"
    db = observe.initialize(path)
    now = time.time()
    with db:
        observe.put(
            db,
            "snapshot",
            {
                "schema": 1,
                "times": {"queue": now - 130},
                "failed": [],
                "jobs": [
                    {
                        "owner": "secretowner",
                        "run_id": "run-1",
                        "task_id": "task",
                        "backend": "k8s",
                        "workload": "review",
                        "stages": ["format"],
                    }
                ],
                "truncated": False,
            },
        )
        observe.put(db, "complete", now)
        for i, outcome in enumerate(("error", "error", "not_passed")):
            db.execute(
                "INSERT INTO jobs VALUES(?,?,?,?,?,?,?)",
                (str(i), now - 500, "r", "review", outcome, "user", "Build"),
            )
    assert "secretowner" not in query.query("run-1", False, path)
    assert "secretowner" in query.query("run-1", True, path)
    assert "缓存" in query.query("run-1", True, path)
    assert "用户 1" in query.query("errors", False, path)
    assert "secretowner" not in query.query("任务 1", False, path)
    assert "secretowner" not in query.query("run-1; DROP TABLE jobs", True, path)
    assert (
        json.loads(db.execute("SELECT v FROM meta WHERE k='complete'").fetchone()[0])
        == now
    )


def test_monitor_failure_does_not_replace_committed_snapshot(tmp_path):
    class Offline:
        def poll(self):
            raise TimeoutError

    from contextlib import closing

    with closing(observe.initialize(tmp_path / "state")) as db:
        observe.put(db, "snapshot", {"saved": True})
        assert not observe.tick(db, Offline(), lambda: None)
        assert observe.get(db, "snapshot") == {"saved": True}
        assert set(
            json.loads(db.execute("SELECT errors FROM polls").fetchone()[0])
        ) == {"monitor", "ingress"}


def test_outbox_restart_timeout_revocation_and_expiry(tmp_path, monkeypatch):
    from deploy.feishu_ops import gateway

    path = tmp_path / "delivery.db"
    cfg = {"allowed_open_ids": ["admin"], "app_id": "app"}
    now = 100000
    monkeypatch.setattr(gateway.time, "time", lambda: now)
    monkeypatch.setattr(
        query,
        "read_view",
        lambda command, private: query.View("private" if private else "summary", []),
    )
    gateway.init(path)
    msg = SimpleNamespace(
        message_type="text",
        content=json.dumps({"text": "/ops 任务"}),
        mentions=[],
        message_id="original",
        chat_id="chat",
        chat_type="p2p",
    )
    event = SimpleNamespace(
        message=msg,
        sender=SimpleNamespace(
            sender_type="user", sender_id=SimpleNamespace(open_id="admin")
        ),
    )
    data = SimpleNamespace(
        event=event, header=SimpleNamespace(app_id="app", tenant_key="tenant")
    )
    attempts = []

    def transport(mid, nonce, body):
        attempts.append((mid, nonce, body.text()))
        if len(attempts) == 1:
            raise TimeoutError
        return "reply"

    assert gateway.receive(data, cfg, path)
    with pytest.raises(TimeoutError):
        gateway.deliver(transport, cfg, path)
    gateway.init(path)
    assert gateway.receive(data, cfg, path)
    assert not gateway.deliver(transport, cfg, path)
    now += 10
    cfg["ops_admin_ids"] = []
    assert gateway.deliver(transport, cfg, path)
    assert attempts[0][:2] == attempts[1][:2]
    assert [item[2] for item in attempts] == ["private", "summary"]
    assert not gateway.deliver(transport, cfg, path)
    msg.message_id = "revoked"
    assert gateway.receive(data, cfg, path)
    assert gateway.deliver(transport, {"allowed_open_ids": []}, path)
    msg.message_id = "expired"
    assert gateway.receive(data, cfg, path)
    now += 3601
    assert not gateway.deliver(transport, cfg, path)
    assert len(attempts) == 2
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT mid,sent FROM outbox").fetchall() == [
            ("original", "reply")
        ]


def test_route_deduplication_and_callback_scope(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS

    from deploy.feishu_ops import gateway

    out = tmp_path / "delivery.db"
    gateway.init(out)
    cfg = {"allowed_open_ids": ["admin", "second"], "app_id": "a"}
    sender = NS(sender_type="user", sender_id=NS(open_id="admin"))
    msg = NS(
        message_type="text",
        content=json.dumps({"text": "@_user_1 /ops 任务"}),
        mentions=[NS(key="@_user_1")],
        message_id="m",
        chat_id="c",
        chat_type="group",
    )
    ev = NS(message=msg, sender=sender)
    data = NS(event=ev, header=NS(app_id="a", tenant_key="t"))
    sent = []
    monkeypatch.setattr(
        query,
        "read_view",
        lambda command, private: query.View("private" if private else "summary", []),
    )

    def send(mid, ticket, body):
        sent.append((mid, ticket, body.text()))
        return "card-id"

    for _ in range(2):
        assert gateway.receive(data, cfg, out)
    assert gateway.deliver(send, cfg, out)
    assert not gateway.deliver(send, cfg, out)
    assert sent[0][2] == "summary"
    ev.operator = NS(open_id="admin")
    ev.context = NS(open_chat_id="c", open_message_id="card-id")
    ev.action = NS(value={"view": "状态", "ticket": sent[0][1]})
    assert gateway.refresh(data, cfg, out)
    ev.action.value["view"] = "任务 2"
    assert gateway.refresh(data, cfg, out) is None
    ev.action.value["view"] = "状态"
    ev.operator.open_id = "second"
    assert gateway.refresh(data, cfg, out) is None
    ev.operator.open_id = "admin"
    ev.context.open_chat_id = "fwd"
    assert gateway.refresh(data, cfg, out) is None
    msg.message_id = "m2"
    msg.chat_type = "p2p"
    assert gateway.receive(data, cfg, out)
    assert gateway.deliver(send, cfg, out)
    assert sent[-1][2] == "private"
    ev.context.open_chat_id = msg.chat_id
    ev.action.value = {"view": "队列", "ticket": sent[-1][1]}
    assert gateway.refresh(data, cfg, out)
    assert gateway.refresh(data, dict(cfg, ops_admin_ids=[]), out) is None
    sender.sender_id.open_id = "unauthorized"
    msg.message_id = "m3"
    assert gateway.receive(data, cfg, out)
    assert not gateway.deliver(send, cfg, out)
    msg.content = json.dumps({"text": "other chat"})
    assert not gateway.receive(data, cfg, out)
    sender.sender_id.open_id = "admin"
    msg.parent_id = "card-id"
    msg.message_id = "followup"
    msg.chat_type = "group"
    for text in ("@_user_1 hello", "@_user_1 系统状态", "@_user_1 /opsx"):
        msg.content = json.dumps({"text": text})
        assert gateway.receive(data, cfg, out)
        assert not gateway.deliver(send, cfg, out)
    msg.chat_type = "p2p"
    msg.content = json.dumps({"text": "状态"})
    assert gateway.receive(data, cfg, out)
    assert gateway.deliver(send, cfg, out)
    msg.parent_id = "unrelated"
    msg.content = json.dumps({"text": "other chat"})
    assert not gateway.receive(data, cfg, out)
    with sqlite3.connect(out) as db:
        assert dict(
            db.execute("SELECT event,sum(total) FROM activity GROUP BY event")
        ) == {
            "received-group": 1,
            "received-p2p": 2,
            "reply-api-accepted": 3,
            "callback": 2,
        }
        assert not db.execute("SELECT 1 FROM outbox WHERE request!=''").fetchone()


def test_dashboard_separates_queue_depth_from_alerts_and_stale_data(tmp_path):
    from deploy.feishu_ops import gateway

    path = tmp_path / "snapshot.db"
    now = time.time()
    snapshot = {
        "schema": 1,
        "times": dict.fromkeys(observe.SOURCES, now),
        "failed": [],
        "counts": {
            "review": {"running": 12, "queued": 0},
            "rollout": {"running": 29, "queued": 105},
        },
        "free": {"/": 140.8e9, "/data": 310.5e9},
        "ram": 16 * 2**30,
        "cpu": 25.5,
        "load": 6.2,
        "memory": 47.1,
        "versions": {
            "reader": ["0.8.61", None],
            "writer": ["0.8.61"],
            "worker": ["0.8.61"],
        },
        "database": "Ready",
        "leases": 0,
        "waits": [{"reason": "quota", "jobs": 12}],
        "builds": {"active": 2, "waiting": 1, "publishing": 0},
        "jobs": [{"owner": "hidden"}],
        "runs": [{"owner": "private-user", "queued": 1, "waiting_since": now - 3660}],
        "runs_truncated": True,
        "ack": {
            "end": now,
            "current": {
                "pods": {"used": 30, "total": 60},
                "cpu": {"used": 20, "total": 80},
                "pending": 2,
            },
        },
    }
    with closing(observe.initialize(path)) as db:
        with db:
            observe.put(db, "snapshot", snapshot)
            db.execute(
                "INSERT INTO polls(t,ok,errors) VALUES(?,1,?)", (now, '["reader"]')
            )
            db.execute("CREATE TABLE ingress(t REAL PRIMARY KEY, ms REAL)")
            db.execute("INSERT INTO ingress VALUES(?,12)", (now,))
        view = query.read_view(path=path)
        assert view.color == "orange" and "待确认 · 读取服务异常" in view.lines
        with db:
            snapshot["versions"]["reader"][1] = "0.8.61"
            observe.put(db, "snapshot", snapshot)
            db.execute("UPDATE polls SET errors='[]'")
            db.executemany(
                "INSERT INTO queue_samples VALUES(?,?,?)",
                [
                    (now - 3600, 37, 80),
                    (now - 2700, 40, 90),
                    (now, 41, 105),
                ],
            )
        view = query.read_view(path=path)
        assert view.color == "green" and not view.lines and not view.sections
        assert "运行 41 · 排队 105" in view.text()
        assert "最早提交已等 1 小时 1 分（已采集 Run）" in view.text()
        payload = gateway.card(view, "sample")
        assert payload["header"]["template"] == "green"
        assert payload["header"]["title"]["content"].startswith("🟢")
        elements = payload["body"]["elements"]
        chart_specs = [el["chart_spec"] for el in elements if el["tag"] == "chart"]
        ring, line = chart_specs
        assert ring["type"] == "pie" and ring["innerRadius"] > 0
        assert [row["任务"] for row in ring["data"]["values"]] == [41, 105]
        assert line["type"] == "line" and line["invalidType"] == "break"
        assert ring["color"] == line["color"]
        assert any(row["数值"] is None for row in line["data"]["values"])
        assert [el["tag"] for el in elements].count("column_set") == 1
        content = json.dumps(payload, ensure_ascii=False)
        for detail in (
            "private-user",
            "hidden",
            "排队列表",
            "运行任务",
            "Review",
            "0.8.61",
            "容量延期",
            "Pending Pod",
        ):
            assert detail not in content
        trend = query.read_view("趋势", path=path)
        assert "容量延期 配额 12" in trend.text()
        assert "Review · 运行 12 · 排队 0" in trend.text()
        public = json.dumps(gateway.card(trend, "sample"), ensure_ascii=False)
        assert "任务" not in {
            e["behaviors"][0]["value"]["view"]
            for el in gateway.card(trend, "sample")["body"]["elements"]
            if el["tag"] == "column_set"
            for col in el["columns"]
            for e in col["elements"]
            if e["tag"] == "button"
        }
        assert "private-user" not in public
        private = json.dumps(
            gateway.card(query.read_view("趋势", private=True, path=path), "sample"),
            ensure_ascii=False,
        )
        assert '"view": "队列"' in private and '"view": "任务"' in private
        assert "0.8.61" in query.read_view("详情", path=path).text()
        with db:
            db.execute("UPDATE ingress SET ms=NULL")
        assert query.read_view(path=path).color == "orange"
        with db:
            db.executemany(
                "INSERT INTO incidents VALUES(?,?,2,3,0,1)",
                [("ingress", 3), ("history-lag", 1), ("worker", 2), ("version", 4)],
            )
        alert = query.read_view(path=path)
        assert alert.color == "red" and "入口探测失败" in alert.lines[0]
        assert len(alert.lines) == 1
        route_cache = tmp_path / "routing.json"
        routing = {"sampled_at": now, "docker": 105, "landlock": 1, "runs": 1}
        route_cache.write_text(json.dumps(routing))
        red_with_route = query.read_view(path=path)
        assert (
            red_with_route.color == "red" and "入口探测失败" in red_with_route.lines[0]
        )
        assert (
            "Landlock 验证需 Docker · 1 项排队（Docker 共 105 项）"
            in red_with_route.lines[1]
        )
        assert (
            gateway.card(alert, "sample")["body"]["elements"][-1]["columns"][1][
                "elements"
            ][0]["type"]
            == "primary_filled"
        )
        with db:
            db.execute("DELETE FROM incidents")
            db.execute("UPDATE ingress SET t=t-65")
            snapshot["times"]["queue"] -= 65
            snapshot["times"]["operations"] -= 65
            observe.put(db, "snapshot", snapshot)
        cached = query.read_view(path=path)
        assert cached.color == "orange"
        assert "当前任务（缓存）" in cached.text()
        assert "缓存 服务、队列" in cached.text()
        assert "容量延期" not in query.read_view("趋势", path=path).text()
        with db:
            db.execute("UPDATE ingress SET t=t+65, ms=11")
            snapshot["times"] = dict.fromkeys(observe.SOURCES, now)
            snapshot["builds"] = {
                "active": 7,
                "waiting": 2,
                "building": 2,
                "publishing": 1,
                "pulling": 1,
                "download_bps": 3_500_000,
                "truncated": True,
            }
            observe.put(db, "snapshot", snapshot)
        live = query.read_view(path=path)
        assert live.color == "orange" and live.title == "队列有兼容性限制"
        assert "1 项排队（Docker 共 105 项）" in live.text()
        assert live.build_summary == (
            "🧱 镜像 · 排队 2 · 构建 2 · 推送 1 · 拉取 1 · 准备 1 · 实测 ↓ 3.5 MB/s · 部分采样"
        )
        assert live.build_summary in json.dumps(
            gateway.card(live, "sample"), ensure_ascii=False
        )
        route_cache.write_text(json.dumps({**routing, "sampled_at": now - 151}))
        assert "Landlock" not in query.read_view(path=path).text()
        route_cache.write_text(json.dumps({**routing, "docker": 0}))
        assert "Landlock" not in query.read_view(path=path).text()
        with db:
            snapshot["failed"] = ["builds"]
            observe.put(db, "snapshot", snapshot)
        assert query.read_view(path=path).build_summary == "🧱 镜像 · 采样未更新"
        with db:
            for row in snapshot["counts"].values():
                row.update(running=0, queued=0)
            observe.put(db, "snapshot", snapshot)
            db.execute("DELETE FROM queue_samples")
        idle = gateway.card(query.read_view(path=path), "sample")
        encoded = json.dumps(idle, ensure_ascii=False)
        assert "当前无运行或排队任务" in encoded and "趋势样本不足" in encoded
        assert not any(el["tag"] == "chart" for el in idle["body"]["elements"])


def test_history_excludes_stale_samples_and_does_not_bridge_missing_data():
    from deploy.feishu_ops import trends

    with closing(observe.initialize(":memory:")) as db:
        snap = {
            "times": {"queue": 10000, "host": 10000},
            "counts": {
                "review": {"running": 2, "queued": 8},
                "rollout": {"running": 1, "queued": 0},
            },
            "cpu": 20,
            "memory": 50,
            "free": {"/": 130e9, "/data": 210e9},
        }
        observe.sample_trends(db, snap, {"stale-host"})
        observe.sample_trends(db, snap, {"stale-host"})
        assert db.execute("select count(*) from host_samples").fetchone() == (0,)
        assert db.execute("select count(*) from queue_samples").fetchone() == (1,)
        assert trends.samples(db, "queue", 10000) is None
        snap["times"]["queue"] = 10180
        snap["counts"]["review"]["queued"] = 0
        observe.sample_trends(db, snap, set())
        series = trends.samples(db, "queue", 10180)
        assert series.points[0][0] == trends.label(10180 - 3600)
        assert all(p[1:] == (None, None) for p in series.points[:-4])
        assert [p[1:] for p in series.points[-4:]] == [
            (3, 8),
            (None, None),
            (None, None),
            (3, 0),
        ]


def test_short_queue_history_keeps_requested_window_and_actual_coverage():
    from deploy.feishu_ops import trends

    end = 100000
    with closing(observe.initialize(":memory:")) as db:
        db.executemany(
            "INSERT INTO queue_samples VALUES(?,?,?)",
            [(t, 69, 102) for t in range(end - 720, end + 1, 30)],
        )
        for hours in (1, 6):
            series = trends.samples(db, "queue", end, hours)
            assert series.points[0] == (trends.label(end - hours * 3600), None, None)
            assert series.points[-1] == (trends.label(end), 69, 102)
            assert (
                f"实测 {trends.label(end - 720)}–{trends.label(end)}" in series.coverage
            )
            assert series.queue_peak == 102


def test_feishu_limits_keep_display_precision_and_do_not_label_each_sample():
    from deploy.feishu_ops import gateway, trends

    series = trends.Series(
        "disk",
        ("占用",),
        [("10:01", 396.044632064), ("10:02", None)],
        limits=(("告警", 420.120602624, "#E33E50"),),
    )
    spec = gateway.chart(series)["chart_spec"]
    assert [x["数值"] for x in spec["data"]["values"]] == [396.0, None, 420.1, 420.1]
    assert spec["label"]["visible"] is False and spec["media"] == []
    assert series.limits[0][1] == 420.120602624


def test_hourly_chart_counts_jobs_separately_from_distinct_runs(tmp_path):
    from deploy.feishu_ops import gateway

    path = tmp_path / "state"
    now = 10000
    with closing(observe.initialize(path)) as db, db:
        observe.put(
            db, "snapshot", {"schema": 1, "failed": [], "times": {"queue": now}}
        )
        observe.put(db, "complete", now)
        db.execute("INSERT INTO polls(t,ok) VALUES(?,1)", (now,))
        for i, t in enumerate([6399, 6400, 6700, 9999, 10000]):
            db.execute(
                "INSERT INTO jobs VALUES(?,?,?,?,?,?,?)",
                (str(i), t, "private-run", "review", "error", "user", "Build"),
            )
        db.commit()
        view = query.report(db, "小时报", False, now)
        assert "用户 1" in view.text()
        assert [p[1] for p in view.chart.points] == [1, 1] + [0] * 9 + [1]
        assert "private-run" not in json.dumps(gateway.card(view, "n"))


def test_disk_chart_tracks_limits_short_peaks_and_capacity_changes():
    from deploy.feishu_ops import gateway, trends

    with closing(observe.initialize(":memory:")) as db:
        for t, total, free in [
            (9100, 450, 98),
            (9300, 500, 103),
            (9500, 500, 99),
            (9520, 500, 150),
            (9999, 500, 140),
        ]:
            db.execute(
                "INSERT INTO host_samples(t,root_total,root_free,data_total,data_free,ram) VALUES(?,?,?,?,?,?)",
                (
                    t,
                    total * 10**9,
                    free * 10**9,
                    1000 * 10**9,
                    200 * 10**9,
                    3 * 1024**3,
                ),
            )
        series = trends.samples(db, "root", 10000, capacity=500 * 10**9)
        assert max(r[1] or 0 for r in series.points) == 401
        assert [r[1] for r in series.limits] == [400, 380]
        spec = gateway.chart(series)["chart_spec"]
        assert {
            x["数值"] for x in spec["data"]["values"] if x["指标"].startswith("告警")
        } == {400}
        assert [
            x[1]
            for x in trends.samples(db, "data", 10000, capacity=1000 * 10**9).limits
        ] == [900]
        assert trends.samples(db, "ram", 10000).limits[0][1] == 4
        assert trends.samples(db, "root", 10000, capacity=600 * 10**9) is None


def test_disk_alarm_boundary_and_confirmation():
    now = 10000
    snapshot = {
        "times": {s: now for s in observe.SOURCES},
        "failed": [],
        "free": {"/": 100e9, "/data": 100e9},
        "versions": {"reader": ["v"], "writer": ["v"], "worker": ["v"]},
        "database": "Ready",
        "leases": 0,
        "through": now,
        "ram": 4 * 1024**3,
    }
    assert not observe.problems(snapshot, now)
    snapshot["free"] = {"/": 100e9 - 1, "/data": 100e9 - 1}
    with closing(observe.initialize(":memory:")) as db:
        for dt, expected in [(0, 1), (29, 1), (30, 2)]:
            observe.record(db, observe.problems(snapshot, now + dt), now + dt, True)
            assert (
                db.execute(
                    "select count(*) from incidents where opened is not null"
                ).fetchone()[0]
                == expected
            )


def test_ack_complete_and_partial_minutes_are_not_mixed(tmp_path):
    from cosmosforge.monitor.operations.ack import report
    from deploy.feishu_ops import gateway

    db = tmp_path / "ack.sqlite3"

    def record(t, measured, cpu, used):
        usage = {
            "running_pods": 2,
            "active_pods": 2,
            "metrics_pods": measured,
            "pending_pods": 0,
            "sampled_usage": {"cpu_cores": cpu, "memory_bytes": 2**30},
            "timestamp": query.datetime.datetime.fromtimestamp(
                t, query.SHANGHAI
            ).isoformat(),
        }
        return report(
            db,
            "fixture",
            {
                "usage": usage,
                "quotas": [
                    {"resources": {"requests.cpu": {"used": used, "hard": 100}}}
                ],
            },
            t,
        )

    record(6000, 2, 90, 90)
    record(6010, 2, 10, 20)
    ack = record(6060, 1, 5, 40)
    assert ack["minutes"] == 2
    assert ack["average"]["cpu"]["percent"] == pytest.approx(30)
    assert ack["average"]["actual"]["cpu"] == 10
    assert "actual" not in ack["current"] and ack["current"]["observed"]["cpu"] == 5
    view = query.ack_view(query.View("", []), {**ack, "failed": False}, 6260)
    assert view.color == "orange" and "已测小计" in view.text()
    assert gateway.card(view, "test")["schema"] == "2.0"
    assert "actual" not in record(9600, 1, 4, 10)["average"]
