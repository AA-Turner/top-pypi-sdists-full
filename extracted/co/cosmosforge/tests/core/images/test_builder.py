from pathlib import Path
import subprocess

import pytest

from cosmosforge.core.images import builder


def test_slow_cache_check_is_retried(tmp_path, monkeypatch):
    from types import SimpleNamespace

    results = iter([subprocess.TimeoutExpired("docker image inspect", 20),
                    SimpleNamespace(returncode=0)])

    def inspect(*args, **kwargs):
        result = next(results)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(builder.subprocess, "run", inspect)
    monkeypatch.setattr(builder, "sleep", lambda delay: None)
    assert builder.cached("cached:v1")


def test_inspection_uses_separate_transport_without_redirecting_builds(monkeypatch):
    from types import SimpleNamespace
    from cosmosforge.core.images.remote import engine_env

    env = engine_env("unix:///build.sock", base={}, inspect_host="unix:///inspect.sock")
    def inspect(args, **kwargs):
        assert kwargs["env"]["DOCKER_HOST"] == "unix:///inspect.sock"
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(builder.subprocess, "run", inspect)
    assert builder.cached("cached:v1", env=env)
    assert env["DOCKER_HOST"] == "unix:///build.sock"
    assert "COSMOSFORGE_DOCKER_INSPECT_HOST" not in engine_env("unix:///other.sock", base=env)


@pytest.mark.parametrize("message", [b"Error response from daemon: No such image: absent:v1\n",
                                     b"Error: No such object: absent:v1\n"])
def test_only_confirmed_missing_image_is_a_cache_miss(monkeypatch, message):
    from types import SimpleNamespace
    monkeypatch.setattr(builder.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=1, stderr=message))
    monkeypatch.setattr(builder, "sleep", lambda _: pytest.fail("missing image must not retry"))
    assert builder.cached("absent:v1") is False


def test_broken_docker_connection_is_not_a_cache_miss(monkeypatch):
    from types import SimpleNamespace
    calls = []
    def inspect(*args, **kwargs):
        calls.append(kwargs["timeout"])
        return SimpleNamespace(returncode=1, stderr=b"Cannot connect to the Docker daemon")
    monkeypatch.setattr(builder.subprocess, "run", inspect)
    monkeypatch.setattr(builder, "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="Cannot connect to the Docker daemon"):
        builder.cached("cached:v1")
    assert calls == [20, 40, 60]


def test_inspection_timeout_has_a_bounded_increasing_budget(monkeypatch):
    calls = []
    def inspect(args, **kwargs):
        calls.append(kwargs["timeout"])
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])
    monkeypatch.setattr(builder.subprocess, "run", inspect)
    monkeypatch.setattr(builder, "sleep", lambda _: None)
    with pytest.raises(subprocess.TimeoutExpired):
        builder.cached("cached:v1")
    assert calls == [20, 40, 60]


def test_cache_hit_does_not_download(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: True)
    monkeypatch.setattr(builder, "run", lambda *a, **kw: pytest.fail("unexpected build"))
    builder.build(tmp_path, tmp_path, "cached:v1", tmp_path)


def test_domestic_failure_retries_original_context(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setenv("HTTP_PROXY", "http://unwanted")
    monkeypatch.setenv("COSMOSFORGE_FALLBACK_PROXY", "http://127.0.0.1:13128")
    calls = []

    def run(args, log, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            assert "HTTP_PROXY" not in kwargs["env"]
            raise RuntimeError("mirror unavailable")
        assert kwargs["env"]["HTTP_PROXY"] == "http://127.0.0.1:13128"

    monkeypatch.setattr(builder, "run", run)
    original, domestic = tmp_path / "upstream", tmp_path / "domestic"
    builder.build(original, domestic, "test:v1", tmp_path)
    assert calls[0][-1] == str(domestic)
    assert calls[1][-1] == str(original)
    assert "--network=host" in calls[1]
    assert "HTTPS_PROXY=http://127.0.0.1:13128" in calls[1]


def test_domestic_success_never_uses_proxy(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    calls = []
    monkeypatch.setattr(builder, "run", lambda args, *a, **kw: calls.append(args))
    builder.build(tmp_path, tmp_path, "test:v1", tmp_path)
    assert len(calls) == 1
    assert calls[0][1] == "build"


def test_vision_dataset_cache_is_passed_as_build_context(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    cache = tmp_path / "vision"
    cache.mkdir()
    monkeypatch.setattr(builder, "vision_cache", lambda: cache)
    context = tmp_path / "staged"
    context.mkdir()
    (context / "Dockerfile").write_text(
        "FROM python:3.11\nRUN --mount=type=bind,from=cf-vision-archives,target=/tmp/cache echo ok\n")
    calls = []
    monkeypatch.setattr(builder, "run", lambda args, *a, **kw: calls.append(args))
    builder.build(tmp_path / "original", context, "test:v1", tmp_path)
    args = calls[0]
    assert args[args.index("--build-context") + 1] == f"cf-vision-archives={cache}"


def test_unavailable_pypi_index_tries_another_domestic_index(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setenv("COSMOSFORGE_PYPI_FALLBACK_MIRROR", "https://backup.example/simple")
    context = tmp_path / "staged"
    context.mkdir()
    default = builder._mirror_values()[1]
    source = (f"ENV PIP_INDEX_URL={default} HF_ENDPOINT=https://hf-mirror.com\n"
              f"ARG PIP_INDEX_URL={default}\n")
    (context / "Dockerfile").write_text(source)

    def run(args, log, **kwargs):
        if log.name == "build-mirrors.log":
            log.write_text("ERROR: Could not find a version that satisfies the requirement numpy (from versions: none)")
            raise RuntimeError("build error")
        assert log.name == "build-mirrors-pypi-fallback.log"
        assert args[-1] == str(context)
        assert Path(args[args.index("-f") + 1]).read_text() == (
            "ENV PIP_INDEX_URL=https://backup.example/simple HF_ENDPOINT=https://hf-mirror.com\n"
            "ARG PIP_INDEX_URL=https://backup.example/simple\n"
        )

    monkeypatch.setattr(builder, "run", run)
    builder.build(tmp_path / "original", context, "test:v1", tmp_path)
    assert (context / "Dockerfile").read_text() == source


def test_stalled_mirror_leaves_time_for_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setattr(builder, "fallback_proxy", lambda: "http://127.0.0.1:13128")
    elapsed = 0
    monkeypatch.setattr(builder, "monotonic", lambda: elapsed)

    def run(args, log, *, env, timeout, export_deadline=None):
        nonlocal elapsed
        if log.name == "build-mirrors.log":
            assert export_deadline == 900
            assert timeout == 450
            elapsed += timeout
            raise subprocess.TimeoutExpired(args, timeout)
        assert timeout == 450
        elapsed += 20
        assert elapsed <= 900
        assert elapsed - 20 + timeout <= 900

    monkeypatch.setattr(builder, "run", run)
    builder.build(tmp_path, tmp_path, "test:v1", tmp_path, timeout=900)
    assert elapsed == 470


def test_builder_job_loss_is_retried_but_invalid_dockerfile_is_not(tmp_path, monkeypatch):
    from types import SimpleNamespace

    responses = iter([
        b'ERROR: failed to build: NotFound: forwarding Ping: no such job abc',
        b'ERROR: Dockerfile parse error',
    ])
    monkeypatch.setattr(builder, 'sleep', lambda seconds: None)

    def run(args, *, stdout, **kwargs):
        stdout.write(next(responses))
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(builder, 'monitored_run', lambda args, log, stream, **kw: run(args, stdout=stream))
    log = tmp_path / 'overlay.log'
    with pytest.raises(RuntimeError, match='overlay.log'):
        builder.run(['docker', 'build', '.'], log)
    assert b'Dockerfile parse error' in log.read_bytes()


@pytest.mark.parametrize(("cause", "message"), [
    ("ModuleNotFoundError: No module named 'requests'", "Missing Python module 'requests'"),
    ("importlib.metadata.PackageNotFoundError: No package metadata was found for tzdata",
     "Missing Python package metadata for 'tzdata'"),
    ("ERROR: Cannot install a==1 and b==2 because these package versions have conflicting dependencies.",
     "Incompatible package pins (a==1 and b==2)"),
    ("ERROR: Package 'zarr' requires a different Python: 3.11.18 not in '>=3.12'",
     "zarr requires Python >=3.12, but the image runs Python 3.11.18"),
])
def test_dependency_error_stops_build_fallback(tmp_path, monkeypatch, cause, message):
    from types import SimpleNamespace
    from cosmosforge.core.images.policy.dependencies import BuildDependencyError

    calls = []

    def build(args, log, stream, **kwargs):
        calls.append(log)
        stream.write(f"#4 [2/3] RUN python check.py\n#4 1.0 {cause}\n"
                     "#4 ERROR: process failed\nDockerfile:12\n".encode())
        return SimpleNamespace(returncode=1)

    monkeypatch.delenv("COSMOSFORGE_UPSTREAM_SSH", raising=False)
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setattr(builder, "fallback_proxy", lambda: "http://127.0.0.1:13128")
    monkeypatch.setattr(builder, "monitored_run", build)
    with pytest.raises(BuildDependencyError) as caught:
        builder.build(tmp_path, tmp_path, "test:v1", tmp_path)
    assert message in str(caught.value)
    assert "Dockerfile:12" in str(caught.value)
    assert [log.name for log in calls] == ["build-mirrors.log"]


@pytest.mark.parametrize('domain', ['download.pytorch.org', 'download-r2.pytorch.org'])
def test_explicit_torch_source_uses_relay_without_losing_mirrors(tmp_path, monkeypatch, domain):
    monkeypatch.setattr(builder, 'cached', lambda image: False)
    monkeypatch.setenv('COSMOSFORGE_BUILD_OWNER', 'alice')
    monkeypatch.setenv('COSMOSFORGE_TRUSTED_BUILD_OWNERS', 'alice')
    monkeypatch.setenv('COSMOSFORGE_FALLBACK_PROXY', 'http://127.0.0.1:13128')
    (tmp_path / 'Dockerfile').write_text(
        f'FROM python:3.11\nRUN pip install torch --index-url https://{domain}/whl/cpu\n')
    calls = []
    monkeypatch.setattr(builder, 'run', lambda args, *a, **kw: calls.append(args))
    builder.build(tmp_path / 'original', tmp_path, 'test:v1', tmp_path)
    assert len(calls) == 1
    args = calls[0]
    assert args[-1] == str(tmp_path)
    assert '--network=host' in args
    assert 'HTTPS_PROXY=http://127.0.0.1:13128' in args
    bypass = next(arg for arg in args if arg.startswith('NO_PROXY='))
    assert 'mirrors.aliyun.com' in bypass and 'pypi.tuna.tsinghua.edu.cn' in bypass
    assert 'pytorch.org' not in bypass


def test_torch_relay_requires_trusted_owner(tmp_path, monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_BUILD_OWNER', 'bob')
    monkeypatch.setenv('COSMOSFORGE_TRUSTED_BUILD_OWNERS', 'alice')
    (tmp_path / 'Dockerfile').write_text('RUN pip install torch -i https://download.pytorch.org/whl/cpu')
    assert builder._build_proxy_args(tmp_path) == []


def test_local_pull_falls_back_to_upstream_and_tags_requested_name(tmp_path, monkeypatch):
    upstream = "python:3.12-slim"
    mirror = "mirror.example/library/python:3.12-slim"
    calls = []
    monkeypatch.setattr(builder, "cached", lambda image: False)

    def run(args, log, **kwargs):
        calls.append((args, log.name))
        if args == ["docker", "pull", mirror]:
            raise RuntimeError("mirror unavailable")

    monkeypatch.setattr(builder, "run", run)
    builder.pull_local(mirror, upstream, tmp_path, 30)
    assert calls == [
        (["docker", "pull", mirror], "pull-mirrors.log"),
        (["docker", "pull", upstream], "pull-upstream.log"),
        (["docker", "tag", upstream, mirror], "tag.log"),
    ]


def test_dependency_url_conflict_stops_review_retries(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from cosmosforge.core.k8s.review import _retry_check

    calls = []

    def build(args, log, stream, **kwargs):
        calls.append(log)
        stream.write(b'#12 7.894 Requirements contain conflicting URLs for package `lightglue`:\n')
        return SimpleNamespace(returncode=1)

    def run_check(output):
        builder.run(["docker", "build", "."], output / "build-remote.log")
        pytest.fail("a conflicting dependency must fail the build")

    monkeypatch.setattr(builder, "monitored_run", build)
    monkeypatch.setenv("COSMOSFORGE_REVIEW_RETRIES", "2")
    result, _ = _retry_check(tmp_path, "oracle-nop", {}, run_check)
    assert result.status == "error"
    assert len(calls) == len(result.attempts) == 1
    assert "Conflicting dependency URLs for lightglue" in result.details[0]
    assert str(calls[0]) in result.details[0]


@pytest.mark.parametrize("mirror_pinned", [True, False])
def test_pinned_archive_load_returns_the_tag_used_by_docker(tmp_path, monkeypatch, mirror_pinned):
    digest = "sha256:" + "a" * 64
    image = "registry.internal:5000/team/base@" + digest
    mirror = "mirror/team/base@" + digest if mirror_pinned else "mirror/team/base:latest"
    calls = []
    monkeypatch.setattr(builder, "cached", lambda _: False)
    monkeypatch.setattr(builder, "fallback_proxy", lambda: "http://proxy")

    def run(args, log, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            raise RuntimeError("mirror offline")

    monkeypatch.setattr(builder, "run", run)
    loaded = builder.pull(image, mirror, tmp_path)
    assert calls[0][-2] == "docker://" + (mirror if mirror_pinned else image)
    assert calls[1][-2] == "docker://" + image
    assert calls[2][:3] == ["docker", "load", "-i"]
    assert calls[1][-1] == f"docker-archive:{calls[2][-1]}:{loaded}"
    assert "@" not in loaded and loaded.endswith(":v1")


@pytest.mark.parametrize("symptom,expected", [
    ("#3 ERROR: failed to resolve source metadata", "build-mirrors.log"),
    ("#7 0.3 ReadTimeoutError", "build-mirrors-pypi-fallback.log"),
    ('#7 ERROR: process "apt-get update" did not complete successfully', "build-overseas.log"),
])
def test_acr_fallback_depends_on_failure_stage(tmp_path, monkeypatch, symptom, expected):
    monkeypatch.setenv("COSMOSFORGE_UPSTREAM_SSH", "relay")
    monkeypatch.setenv("COSMOSFORGE_PYPI_FALLBACK_MIRROR", "https://backup.example/simple")
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setattr(builder, "fallback_proxy", lambda: "http://127.0.0.1:13128")
    monkeypatch.setattr(builder.acr, "fetch", lambda *a, **kw: "cf-base-test:v1")
    (tmp_path / "Dockerfile").write_text(
        f"FROM python:3.12\nENV PIP_INDEX_URL={builder._mirror_values()[1]}\n")
    calls = []

    def run(args, log, **kw):
        calls.append(log.name)
        if len(calls) == 1:
            log.write_text(symptom)
            raise RuntimeError("failed")
        if "pypi" in log.name:
            source = Path(args[args.index("-f") + 1]).read_text()
            assert "FROM cf-base-test:v1" in source and "backup.example" in source

    monkeypatch.setattr(builder, "run", run)
    builder.build(tmp_path, tmp_path, "test:v1", tmp_path)
    assert calls == ["build-upstream-acr.log", expected]


def test_prebuilt_archive_uses_one_deadline(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setattr(builder, "fallback_proxy", lambda: "http://example")
    clock = [0]
    monkeypatch.setattr(builder, "monotonic", lambda: clock[0])
    budgets = []

    def run(args, log, **kwargs):
        budgets.append(kwargs["timeout"])
        if len(budgets) == 1:
            clock[0] += kwargs["timeout"]
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        clock[0] += 5

    monkeypatch.setattr(builder, "run", run)
    builder.pull("python", "mirror/python", tmp_path, 60, prefer_relay=False)
    assert budgets == [30, 30, 25]


def test_prebuilt_pin_uses_local_relay_tag_without_retagging(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "cached", lambda image: False)
    monkeypatch.setattr(builder.acr, "fetch", lambda *args: "cf-base-relay:v1")
    monkeypatch.setattr(builder, "run", lambda *a, **k: pytest.fail("unexpected tag or download"))
    ref = "python@sha256:" + "c" * 64
    assert builder.pull(ref, ref, tmp_path) == "cf-base-relay:v1"


def test_buildx_source_identity_is_unique_without_losing_named_builder(tmp_path, monkeypatch):
    from types import SimpleNamespace
    source = tmp_path / "buildx"
    (source / "instances").mkdir(parents=True)
    (source / "instances/cf-overseas").write_text("named")
    (source / ".buildNodeID").write_text("shared")
    paths = []
    def run(args, log, stream, *, env, timeout):
        root = Path(env["BUILDX_CONFIG"])
        assert root != source and not (root / ".buildNodeID").exists()
        assert (root / "instances/cf-overseas").read_text() == "named"
        (root / ".buildNodeID").write_text("new")
        paths.append(root)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(builder, "monitored_run", run)
    env = {"BUILDX_CONFIG": str(source)}
    for cmd in (["docker", "build", "."], ["docker", "buildx", "build", "--builder", "cf-overseas", "."]):
        builder.run(cmd, tmp_path / "image.log", env=env)
    assert len(set(paths)) == 2 and not any(p.exists() for p in paths)
    assert (source / ".buildNodeID").read_text() == "shared"
    assert env["BUILDX_CONFIG"] == str(source)


@pytest.mark.parametrize('mode', ['confirmed', 'offline', 'private', 'empty', 'timeout', 'different',
                                  'other-step', 'recovered', 'rewrite', 'long'])
def test_retry_decision_uses_current_failed_routes(tmp_path, monkeypatch, mode):
    from types import SimpleNamespace
    from cosmosforge.core.images.policy.dependencies import BuildDependencyError, reported_dependency_error

    monkeypatch.delenv('COSMOSFORGE_UPSTREAM_SSH', raising=False)
    monkeypatch.setenv('COSMOSFORGE_PYPI_MIRROR', 'https://mirror.test/simple')
    monkeypatch.setattr(builder, 'cached', lambda image: False)
    monkeypatch.setattr(builder, 'fallback_proxy', lambda: 'http://localhost:1111')
    (tmp_path / 'Dockerfile').write_text('RUN ' + 'x' * (66000 if mode == 'long' else 1))
    calls = []

    def run(args, log, stream, **kwargs):
        calls.append(log.name)
        first = len(calls) == 1
        if not first and mode in ('recovered', 'rewrite'):
            return SimpleNamespace(returncode=0)
        if mode in ('long', 'rewrite'):
            stream.write(b'ERROR: failed to build: failed to solve: dockerfile line greater than max allowed size of 65535\n')
            return SimpleNamespace(returncode=1)
        index = 'mirror.test' if first else 'pypi.org'
        if mode == 'private':
            index = 'internal.test'
        pin = 'pkg==2' if first or mode != 'different' else 'pkg==3'
        versions = 'none' if mode == 'empty' else '1, 4'
        extra = '--no-index' if mode == 'offline' else ''
        step = '#7' if mode == 'other-step' else '#5'
        if mode == 'timeout':
            stream.write(b'#5 0.1 ReadTimeoutError\n')
        stream.write((
            f'#5 1 Looking in indexes: https://{index}/simple\n'
            f'#5 2 ERROR: Could not find a version that satisfies the requirement {pin} (from versions: {versions})\n'
            f'#5 3 ERROR: No matching distribution found for {pin}\n'
            f'{step} ERROR: process "pip install {extra} {pin}" did not complete successfully: exit code: 1\n'
        ).encode())
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(builder, 'monitored_run', run)
    if mode in ('recovered', 'rewrite'):
        builder.build(tmp_path, tmp_path, 'test:v1', tmp_path)
    else:
        with pytest.raises(RuntimeError) as caught:
            builder.build(tmp_path, tmp_path, 'test:v1', tmp_path)
        terminal = mode in ('confirmed', 'long')
        assert isinstance(caught.value, BuildDependencyError) == terminal
        assert reported_dependency_error(f'{type(caught.value).__name__}: {caught.value}') == terminal
    expected = {'long': 1, 'timeout': 4}
    assert len(calls) == expected.get(mode, 2)
