import json

import pytest

from cosmosforge.monitor.artifacts import error_category
from cosmosforge.monitor.error_details import error_origin, queue_error_category


@pytest.mark.parametrize("message, expected", [
    ("format: Kubernetes exec transfer timed out; oracle-nop: BuildDependencyError: missing module",
     "ACK static review / exec transfer timeout"),
    ("ngrams: ACK static review reference corpus upload: Kubernetes exec transfer timed out",
     "ACK static review / reference corpus upload timeout"),
    ("format: ACK static review checker upload: connection reset by peer",
     "ACK static review / checker upload transport error"),
])
def test_ack_static_review_errors_include_the_transport_stage(tmp_path, message, expected):
    category = queue_error_category(tmp_path, {"error": message, "attempt_id": None})
    assert category == expected
    assert error_origin(category) == "cosmosforge"


@pytest.mark.parametrize("count", [402, 429, 500, 502, 503, 504, 509])
def test_truncation_counts_are_not_http_errors(count):
    message = (f'UnknownApiError: output ... [{count} chars truncated] ... '
               'API Error: No internet route (ENETUNREACH)')
    assert error_category(message) == "Network"


@pytest.mark.parametrize("message, expected", [
    ("HTTP 402 Payment Required", "API quota / billing"),
    ('API Error: 402 {"error":"Insufficient Balance"}', "API quota / billing"),
    ('{"status_code": 402}', "API quota / billing"),
    ("insufficient_quota", "API quota / billing"),
    ("HTTP/1.1 429 Too Many Requests", "API rate limit / overload"),
    ("API Error: 503 Service Unavailable", "API 5xx"),
    ("duration_ms=402 output_tokens=429", "Other execution error"),
    ("API Error: connection_failed", "Network"),
    ('RuntimeError: error: unable to upgrade connection: pods "worker-1" not found', "Pod / container"),
    ("Environment preparation timed out after 600s; see /runs/trial/build/agent/overlay.log",
     "Image overlay build timeout"),
    ("oracle-nop: BuildTimeout: Environment preparation timed out after 600s; see /run/build-mirrors.log",
     "Image preparation timeout"),
    ("│ ValueError: Static network policy inference cannot make a restricted phase   │\n│ public",
     "Harbor network policy conflict"),
    ("oracle-nop: BuildDependencyConflict: Incompatible package pins (x==1 and y==2)",
     "Build / dependency conflict"),
    ("BuildDependencyError: Missing Python module 'requests'", "Build / dependency error"),
])
def test_real_errors_remain_classified(message, expected):
    assert error_category(message) == expected


@pytest.mark.parametrize("category", [
    "Build / Dockerfile command", "Build / unquoted dependency version", "Oracle execution",
    "Oracle / missing Python dependency", "Oracle / missing file", "Verifier / entrypoint unavailable",
    "Build / dependency conflict", "Build / dependency error",
])
def test_task_artifact_errors_are_user_side(category):
    assert error_origin(category) == "user"


@pytest.mark.parametrize("category", [
    "Registry publication", "Kubernetes pod unavailable", "API 5xx", "Network",
    "Pod / container", "Oracle / network",
    "Image overlay build timeout", "Image preparation timeout", "Harbor network policy conflict",
])
def test_platform_errors_are_cosmosforge_side(category):
    assert error_origin(category) == "cosmosforge"


@pytest.mark.parametrize("name, text, expected, origin", [
    ("push.log", "错误: docker login 失败", "Registry login", "cosmosforge"),
    ("push.log", "denied", "Registry publication", "cosmosforge"),
    ("push.log", "错误: docker login 失败\nRefreshing registry credentials once\npush denied",
     "Registry publication", "cosmosforge"),
    ("pull-overseas.log", "Invalid destination name docker-archive:/x: error",
     "Image archive conversion", "cosmosforge"),
    ("pull-overseas.log", "Forbidden", "Image source unavailable", "unresolved"),
    ("build.log", "no space left on device", "Image infrastructure", "cosmosforge"),
    ("build.log", "dockerfile line greater than max allowed size of 65535",
     "Build / Dockerfile syntax", "user"),
    ("build.log", "unknown", "Build / setup", "unresolved"),
])
def test_build_attribution_uses_current_operation(tmp_path, name, text, expected, origin):
    path = tmp_path / "run/harbor/task/attempt/build/agent" / name
    path.parent.mkdir(parents=True)
    path.write_text(text)
    row = dict(run_id="run", task_id="task", attempt_id="attempt",
               error=f"Environment preparation failed (exit 1); see {path}")
    assert queue_error_category(tmp_path, row) == expected
    assert error_origin(expected) == origin


def test_missing_reward_needs_evidence_from_this_attempt(tmp_path):
    path = tmp_path / "run/harbor/task/attempt/job/trial/verifier"
    path.mkdir(parents=True)
    row = dict(run_id="run", task_id="task", attempt_id="attempt",
               error=f"RewardFileNotFoundError: No reward file found at {path}/reward.txt")
    log = path / "test-stdout.txt"
    log.write_text("Exception occurred in preexec_fn.\n" + "x" * 80000)
    assert queue_error_category(tmp_path, row) == "Verifier subprocess setup"
    assert error_origin(queue_error_category(tmp_path, row)) == "unresolved"
    log.write_text("Failed to resolve 'example.org'")
    assert error_origin(queue_error_category(tmp_path, row)) == "unresolved"
    config = path.parents[2] / "task/task/task.toml"
    config.parent.mkdir(parents=True)
    config.write_text('[verifier.environment]\nnetwork_mode = "no-network"\n')
    assert queue_error_category(tmp_path, row) == "Verifier / offline network access"
    row["attempt_id"] = "different"
    assert error_origin(queue_error_category(tmp_path, row)) == "unresolved"


@pytest.mark.parametrize("backend,expected", [
    ("k8s", "ACK verifier / Landlock unavailable"),
    ("docker", "Docker verifier / Landlock ABI mismatch"),
])
def test_preexec_requires_matching_upload_and_sandbox(tmp_path, backend, expected):
    root = tmp_path / "runs"
    run = root / "run"
    verifier = run / "harbor/f__t/attempt/job/trial/verifier"
    verifier.mkdir(parents=True)
    (verifier / "test-stdout.txt").write_text("subprocess.SubprocessError: Exception occurred in preexec_fn.")
    row = dict(run_id="run", task_id="f/t", owner="owner", attempt_id="attempt", backend=backend,
               error=f"RewardFileNotFoundError: No reward file found at {verifier}/reward.txt")
    upload = {"uploaded_at": "2026-12-20T12:00:00Z"}
    (run / "meta.json").write_text(json.dumps({
        "user": "owner", "task_provenance": [{"task_id": "f/t", "upload": upload}]}))
    base = tmp_path / "users/owner/folders/f/tasks/t"
    tests = base / "task/tests"
    tests.mkdir(parents=True)
    (base / "upload.json").write_text(json.dumps(upload))
    (tests / "check.py").write_text("Popen(cmd, preexec_fn=restrict)")
    assert queue_error_category(root, row) == "Verifier subprocess setup"
    (tests / "isolation.py").write_text("TRUNCATE = 1 << 14\nlandlock = libc.syscall(444, attr, 8, 0)")
    assert queue_error_category(root, row) == expected
    assert error_origin(expected) == "cosmosforge"
    if backend == "k8s":
        (tests / "check.py").write_text("run_solver()")
        (verifier / "test-stdout.txt").write_text(
            "Cannot initialize solver isolation\nabi = libc.syscall(create, None, 0, 1)\n"
            "OSError: [Errno 38] Function not implemented")
        (tests / "isolation.py").write_text(
            'create = seccomp.seccomp_syscall_resolve_name(b"landlock_create_ruleset")\n'
            'abi = libc.syscall(create, None, 0, 1)')
        assert queue_error_category(root, row) == expected
    (base / "upload.json").write_text('{"uploaded_at":"2026-12-22T12:00:00Z"}')
    assert queue_error_category(root, row) == "Verifier subprocess setup"


def test_only_latest_rollout_in_current_attempt_can_explain_download(tmp_path):
    row = dict(run_id="run", task_id="t", attempt_id="new", kind="rollout",
               error="Trial retry budget exhausted; trial 1: DownloadVerifierDirError: failed")
    for attempt, hour, truncated in [("old", 12, True), ("new", 9, True), ("new", 10, False)]:
        trial = tmp_path / f"run/harbor/t/{attempt}/cosmosforge-rollout-retry-{hour}/trial"
        trial.mkdir(parents=True)
        (trial / "result.json").write_text(json.dumps({
            "finished_at": f"2026-12-21T{hour:02d}:00:00Z",
            "exception_info": {"exception_type": "DownloadVerifierDirError",
                               "exception_traceback": "tarfile.ReadError: unexpected end of data" if truncated else ""}
        }))
    assert queue_error_category(tmp_path, row) == "Verifier artifact download"
    row["attempt_id"] = "old"
    assert queue_error_category(tmp_path, row) == "Verifier artifact download / truncated tar"


@pytest.mark.parametrize("filename,content,category", [
    ("rewards_detail.json", '{"reward":0}', "Verifier / nonstandard reward file"),
    ("rewards_detail.json", '{"reward":false}', "Reward missing"),
    ("status.json", '{"outcome":"evaluation_infrastructure_failure","failure":{"code":"protocol_error",'
                    '"message":"RunnerError: ReferenceWorld rejected dispatch"}}',
     "Verifier / ReferenceWorld protocol error"),
    ("status.json", '{"failure":"protocol_error"}', "Reward missing"),
    ("test-stdout.txt", "CanteraError thrown by CVodesIntegrator::integrate:\nCVodes error encountered",
     "Verifier / Cantera integration failure"),
])
def test_verifier_failure_evidence(tmp_path, filename, content, category):
    path = tmp_path / "run/harbor/task/attempt/job/trial/verifier"
    path.mkdir(parents=True)
    (path / filename).write_text(content)
    row = dict(run_id="run", task_id="task", attempt_id="attempt",
               error=f"RewardFileNotFoundError: No reward file found at {path}/reward.txt")
    assert queue_error_category(tmp_path, row) == category
    assert error_origin(category) == ("unresolved" if category == "Reward missing" else "user")
    row["attempt_id"] = "different"
    assert queue_error_category(tmp_path, row) == "Reward missing"
