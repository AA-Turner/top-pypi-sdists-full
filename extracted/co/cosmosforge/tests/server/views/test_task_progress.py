import os

from cosmosforge.server.views import task_progress


def test_current_attempt_reports_verifier_transfer_without_reading_old_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(task_progress.store, "harbor_dir",
                        lambda run, task, attempt=None: tmp_path / run / task / (attempt or ""))
    attempt_root = tmp_path / "run" / "task"
    active = attempt_root / "new" / "build" / "verifier"
    active.mkdir(parents=True)
    (active / "build-remote.log").write_text(
        "#5 [internal] load build context\n"
        "#5 transferring context: 2.00MB 2.0s\n"
        "#5 transferring context: 8.00MB 4.0s\n"
    )
    old = attempt_root / "old" / "build" / "agent"
    old.mkdir(parents=True)
    (old / "push.log").write_text("Starting registry push\n")
    out = task_progress.current("run", {"task_id": "task", "attempt_id": "new"})
    assert out["role"] == "verifier"
    assert out["stage"] == "Build"
    assert out["bytes_per_second"] == 3_000_000
    (active / "build-remote.log").write_text(
        "#5 [2/5] RUN pip install --index-url https://user:secret@example.com pytest\n"
        "#5 0.4 Collecting pytest\n"
    )
    out = task_progress.current("run", {"task_id": "task", "attempt_id": "new"})
    assert out["step"] == "[2/5] RUN pip install"
    assert "bytes_per_second" not in out


def test_external_log_symlink_cannot_show_as_progress(tmp_path, monkeypatch):
    monkeypatch.setattr(task_progress.store, "harbor_dir",
                        lambda run, task, attempt=None: tmp_path / run / task / (attempt or ""))
    build = tmp_path / "run" / "task" / "new" / "build"
    build.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "push.log").write_text("Starting registry push\n")
    os.symlink(outside, build / "agent")
    assert not task_progress.current("run", {"task_id": "task", "attempt_id": "new"})


def test_completed_artifacts_override_old_collection_log(tmp_path, monkeypatch):
    from cosmosforge.server.views.resources import progress
    monkeypatch.setattr(task_progress.store, "harbor_dir",
                        lambda run, task, attempt=None: tmp_path / run / task / (attempt or ""))
    monkeypatch.setattr(progress, "verifier", lambda root: "Running")
    from cosmosforge.server.views.resources import live_logs
    monkeypatch.setattr(live_logs, "sample", lambda root, inventory: None)
    trial = tmp_path / "run/task/new/oracle-nop/cosmosforge-eval/trial"
    (trial / "artifacts").mkdir(parents=True)
    (trial / "trial.log").write_text("Collecting main service artifacts\n")
    (trial / "artifacts/manifest.json").write_text('[{"status":"ok"},{"status":"ok"}]')
    out = task_progress.current("run", {"task_id": "task", "attempt_id": "new"})
    assert out["stage"] == "Verify / finalize"
    assert out["step"] == "Artifacts collected: 2/2 entries; verifier Pod Running"
