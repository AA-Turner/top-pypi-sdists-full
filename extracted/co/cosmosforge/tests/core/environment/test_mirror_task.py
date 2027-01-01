import shlex
import subprocess

import pytest
from cosmosforge.core.environment.mirror_task import _dockerfile_with_mirrors, stage_task
import tomllib
import yaml


@pytest.fixture(autouse=True)
def legacy_mirrors(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_DOWNLOAD_PROXY", "")


def test_mirror_task_preserves_submitted_dockerfile(tmp_path):
    source = tmp_path / "source"
    dockerfile = source / "environment" / "Dockerfile"
    dockerfile.parent.mkdir(parents=True)
    dockerfile.write_text("FROM python:3.12-slim\nRUN apt-get update && pip install numpy\n")
    verifier = source / "tests" / "Dockerfile"
    verifier.parent.mkdir()
    verifier.write_text("FROM python:3.12-slim\nRUN pip install pytest\n")
    (source / "instruction.md").write_text("Solve this task")

    staged = stage_task(source, tmp_path / "staged")
    result = (staged / "environment" / "Dockerfile").read_text()
    assert "FROM docker.1ms.run/library/python:3.12-slim" in result
    assert "mirrors.aliyun.com" in result
    assert "pypi.tuna.tsinghua.edu.cn" in result
    assert "RUN apt-get update && pip install numpy" in result
    assert dockerfile.read_text().startswith("FROM python:3.12-slim")
    assert "FROM docker.1ms.run/library/python:3.12-slim" in (
        staged / "tests" / "Dockerfile").read_text()
    assert verifier.read_text().startswith("FROM python:3.12-slim")
    assert (staged / "instruction.md").read_text() == "Solve this task"


def test_mirror_task_handles_multistage_and_other_registries():
    source = ("FROM --platform=linux/amd64 python:3.12-slim AS build\n"
              "FROM ghcr.io/example/image:1\nFROM scratch\n")
    result = _dockerfile_with_mirrors(source)
    assert "FROM --platform=linux/amd64 docker.1ms.run/library/python:3.12-slim AS build" in result
    assert "FROM ghcr.io/example/image:1" in result
    assert "FROM scratch" in result
    assert result.count("ENV PIP_INDEX_URL=") == 2


def test_digest_only_base_gets_apt_mirror():
    result = _dockerfile_with_mirrors("FROM python@sha256:artifact\nRUN apt-get update\n")
    assert "FROM docker.1ms.run/library/python@sha256:artifact" in result
    assert "mirrors.aliyun.com" in result


@pytest.mark.parametrize("ubuntu_mirror", ["mirrors.aliyun.com", ""])
def test_debian_override_cannot_replace_ubuntu_repositories(tmp_path, monkeypatch, ubuntu_mirror):
    monkeypatch.setenv("COSMOSFORGE_APT_MIRROR", "deb.debian.org")
    if ubuntu_mirror:
        monkeypatch.delenv("COSMOSFORGE_UBUNTU_APT_MIRROR", raising=False)
    else:
        monkeypatch.setenv("COSMOSFORGE_UBUNTU_APT_MIRROR", "")
    sources = {
        "sources.list": "deb http://us.archive.ubuntu.com/ubuntu/ noble main\n",
        "sources.list.d/ubuntu.sources": (
            "URIs: http://archive.ubuntu.com/ubuntu/ http://security.ubuntu.com/ubuntu/\n"
            "URIs: https://ports.ubuntu.com/ubuntu-ports/\n"
            "Suites: noble-security\n"
        ),
        "sources.list.d/debian.list": "deb http://security.debian.org/debian-security bookworm-security main\n",
        "sources.list.d/private.list": "deb https://archive.ubuntu.com.example.org/ubuntu/ noble main\n",
    }
    for name, contents in sources.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(contents)

    result = _dockerfile_with_mirrors("FROM ubuntu:24.04\nRUN apt-get update\n")
    rewrite = next(line.removeprefix("RUN ") for line in result.splitlines() if line.startswith("RUN for f"))
    subprocess.run(["sh", "-ec", rewrite.replace("/etc/apt", shlex.quote(str(tmp_path)))], check=True)

    for name, contents in sources.items():
        expected = contents.replace("security.debian.org", "deb.debian.org")
        if ubuntu_mirror:
            for host in ("us.archive", "archive", "security", "ports"):
                expected = expected.replace(f"{host}.ubuntu.com/", f"{ubuntu_mirror}/")
        assert (tmp_path / name).read_text() == expected


def test_pypi_mirror_applies_to_task_build_arguments(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_PYPI_MIRROR", "https://mirror.example/simple")
    result = _dockerfile_with_mirrors(
        'FROM python:3.12\n'
        'ARG PIP_INDEX_URL=https://pypi.org/simple\n'
        'RUN pip install --index-url "https://pypi.org/simple/" numpy\n'
        'ENV UV_INDEX_URL=https://private.example/simple\n'
        'RUN <<EOF\npip install --index-url https://pypi.org/simple numpy\nEOF\n'
    )
    assert "ARG PIP_INDEX_URL=https://mirror.example/simple" in result
    assert 'RUN pip install --index-url "https://mirror.example/simple" numpy' in result
    assert "ENV UV_INDEX_URL=https://private.example/simple" in result
    assert "RUN <<EOF\npip install --index-url https://pypi.org/simple numpy\nEOF" in result


def test_mirror_cifar_keeps_torchvision_download_and_validation(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_CIFAR_MIRROR", "https://mirror.example/cifar")
    result = _dockerfile_with_mirrors(
        'FROM python:3.11\n'
        'RUN python -c "import torchvision.datasets as d; d.CIFAR10(root=\'/data\', download=True)"\n'
        'RUN python -c "import torchvision.datasets as ds; ds.CIFAR100.url = \'https://private.test/file\'; '
        'ds.CIFAR100(root=\'/data\', download=True)"\n'
        'RUN curl https://cave.cs.toronto.edu/kriz/cifar-100-python.tar.gz\n'
    )
    assert ("d.CIFAR10.url = 'https://mirror.example/cifar/cifar-10-python.tar.gz'; "
            "d.CIFAR10(root='/data', download=True)") in result
    assert "ds.CIFAR100.url = 'https://private.test/file'" in result
    assert result.count("ds.CIFAR100.url") == 1
    assert "RUN curl https://mirror.example/cifar/cifar-100-python.tar.gz" in result


def test_mnist_mirror_keeps_torchvision_fallback(monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_MNIST_MIRROR", "https://mirror.example/mnist")
    result = _dockerfile_with_mirrors(
        'FROM python:3.11\n'
        'RUN python3 -c "import torchvision.datasets as d; d.MNIST(root=\'/data\', download=True)"\n'
    )
    assert ("d.MNIST.mirrors = ['https://mirror.example/mnist/'] + d.MNIST.mirrors; "
            "d.MNIST(root='/data', download=True)") in result


def test_vision_cache_is_mounted_and_archives_are_seeded(tmp_path, monkeypatch):
    cache = tmp_path / "vision"
    (cache / "mnist").mkdir(parents=True)
    (cache / "cifar").mkdir()
    for name in ("train-images-idx3-ubyte.gz", "train-labels-idx1-ubyte.gz",
                 "t10k-images-idx3-ubyte.gz", "t10k-labels-idx1-ubyte.gz"):
        (cache / "mnist" / name).touch()
    for name in ("cifar-10-python.tar.gz", "cifar-100-python.tar.gz"):
        (cache / "cifar" / name).touch()
    monkeypatch.setenv("COSMOSFORGE_VISION_DATASET_CACHE", str(cache))
    dockerfile = ('FROM python:3.11\n'
                  'RUN python -c "import torchvision.datasets as d; '
                  "d.MNIST(root='/data', download=True)"
                  '"\n')
    result = _dockerfile_with_mirrors(dockerfile, dataset_cache=cache)
    assert "RUN --mount=type=bind,from=cf-vision-archives,target=/tmp/cf-vision-archives python -c" in result
    assert "_cf_shutil.copyfile('/tmp/cf-vision-archives/mnist/train-images-idx3-ubyte.gz'" in result
    assert "d.MNIST.mirrors = ['https://dataset.bj.bcebos.com/mnist/']" in result
    from cosmosforge.core.environment.mirror_task import vision_cache
    assert vision_cache() == cache


def test_staging_mirrors_ecr_docker_hub_alias_and_pytorch_wheels(tmp_path, monkeypatch):
    monkeypatch.setenv("COSMOSFORGE_PYTORCH_MIRROR", "https://mirror.example/pytorch/")
    source = tmp_path / "submitted"
    environment = source / "environment"
    environment.mkdir(parents=True)
    dockerfile = (
        "FROM public.ecr.aws/docker/library/python:3.11-slim AS build\n"
        "RUN pip install torch==2.0.1+cu117 --index-url https://download.pytorch.org/whl/cu117\n"
        "RUN curl https://download.pytorch.org/models/weights.pth\n"
        "FROM public.ecr.aws/example/other:1\n"
        "RUN <<'EOF'\nhttps://download.pytorch.org/whl/cpu\nEOF\n"
    )
    wheel = "https://download-r2.pytorch.org/whl/cpu/torch-2.0.1%2Bcpu.whl#sha256=pin\n"
    (environment / "Dockerfile").write_text(dockerfile)
    (environment / "requirements.txt").write_text(f"torch @ {wheel}")

    staged = stage_task(source, tmp_path / "staged") / "environment"
    result = (staged / "Dockerfile").read_text()
    assert "FROM docker.1ms.run/library/python:3.11-slim AS build" in result
    assert "torch==2.0.1+cu117 --index-url https://mirror.example/pytorch/cu117" in result
    assert "https://download.pytorch.org/models/weights.pth" in result
    assert "FROM public.ecr.aws/example/other:1" in result
    assert "<<'EOF'\nhttps://download.pytorch.org/whl/cpu\nEOF\n" in result
    assert (staged / "requirements.txt").read_text() == (
        "torch @ https://mirror.example/pytorch/cpu/torch-2.0.1%2Bcpu.whl#sha256=pin\n"
    )
    assert (environment / "Dockerfile").read_text() == dockerfile
    assert (environment / "requirements.txt").read_text() == f"torch @ {wheel}"


def test_mirror_task_can_be_disabled(tmp_path, monkeypatch):
    source = tmp_path / "source"
    (source / "environment").mkdir(parents=True)
    (source / "environment" / "Dockerfile").write_text("FROM ubuntu:24.04\n")
    monkeypatch.setenv("COSMOSFORGE_USE_MIRRORS", "0")
    assert stage_task(source, tmp_path / "unused") == source
    assert not (tmp_path / "unused").exists()


@pytest.mark.parametrize("mirrors", [True, False])
def test_stage_legacy_task_name_without_changing_source(tmp_path, mirrors):
    from harbor.models.task.config import TaskConfig

    source = tmp_path / "source"
    source.mkdir()
    config = source / "task.toml"
    submitted = '[task]\nname = "arkode-root-events"\n[agent]\ntimeout_sec = 1800\n'
    config.write_text(submitted)
    staged = stage_task(source, tmp_path / "staged", mirrors=mirrors)
    harbor_config = TaskConfig.model_validate_toml((staged / "task.toml").read_text())
    assert harbor_config.task.name == "local/arkode-root-events"
    assert harbor_config.agent.timeout_sec == 1800
    assert config.read_text() == submitted


def test_prebuilt_and_compose_images_use_mirrors_without_changing_source(tmp_path):
    source = tmp_path / "prebuilt"
    environment = source / "environment"
    environment.mkdir(parents=True)
    config = source / "task.toml"
    config.write_text('schema_version = "1.4"\n[environment]\n'
                      'docker_image = "python:3.13-slim"\n'
                      '[verifier.environment]\ndocker_image = "ubuntu:24.04"\n')
    compose = environment / "docker-compose.yaml"
    compose.write_text("services:\n  main:\n    image: python:3.13-slim\n"
                       "  cache:\n    image: redis:7\n")
    staged = stage_task(source, tmp_path / "staged")
    data = tomllib.loads((staged / "task.toml").read_text())
    assert data["environment"]["docker_image"] == "docker.1ms.run/library/python:3.13-slim"
    assert data["verifier"]["environment"]["docker_image"] == "docker.1ms.run/library/ubuntu:24.04"
    assert data["environment"]["env"]["PIP_INDEX_URL"].startswith("https://pypi")
    services = yaml.safe_load((staged / "environment" / "docker-compose.yaml").read_text())["services"]
    assert services["main"]["image"] == "docker.1ms.run/library/python:3.13-slim"
    assert services["cache"]["image"] == "docker.1ms.run/library/redis:7"
    assert "npm_config_registry" in services["main"]["environment"]
    assert "docker.1ms.run" not in config.read_text()
    assert "docker.1ms.run" not in compose.read_text()


def test_stage_task_preserves_mixed_harbor_artifact_entries(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    config = source / "task.toml"
    submitted = ('schema_version = "1.4"\n'
                 'artifacts = ["/results", { source = "/app/spec.md" }]\n'
                 '[environment]\ndocker_image = "python:3.13-slim"\n')
    config.write_text(submitted)

    staged = stage_task(source, tmp_path / "staged")

    data = tomllib.loads((staged / "task.toml").read_text())
    assert data["artifacts"] == ["/results", {"source": "/app/spec.md"}]
    assert data["environment"]["docker_image"] == "docker.1ms.run/library/python:3.13-slim"
    assert config.read_text() == submitted


def test_custom_registry_and_explicit_package_sources_are_preserved(tmp_path):
    source = tmp_path / "task"
    source.mkdir()
    (source / "task.toml").write_text('[environment]\n'
        'docker_image = "ghcr.io/example/task:1"\n'
        '[environment.env]\nPIP_INDEX_URL = "https://private.example/simple"\n')
    staged = stage_task(source, tmp_path / "staged")
    data = tomllib.loads((staged / "task.toml").read_text())
    assert data["environment"]["docker_image"] == "ghcr.io/example/task:1"
    assert data["environment"]["env"]["PIP_INDEX_URL"] == "https://private.example/simple"


def test_python_import_inside_continued_run_is_not_a_base_image():
    run = ('RUN python3 -c "\\\n'
           'from huggingface_hub import snapshot_download; \\\n'
           "snapshot_download(repo_id='example/data')\"\n")
    source = 'FROM python:3.12-slim\n' + run
    result = _dockerfile_with_mirrors(source)
    assert result.endswith(run)
    assert result.count('ENV PIP_INDEX_URL=') == 1
    assert 'library/huggingface_hub' not in result


def test_heredoc_body_and_quoted_shift_are_preserved():
    body = "RUN <<'PY'\nfrom pathlib import Path\nFROM ubuntu:24.04\nPY\n"
    source = 'FROM python:3.12-slim\n' + body + 'RUN echo "<<EOF"\nFROM ubuntu:24.04\n'
    result = _dockerfile_with_mirrors(source)
    assert body in result
    assert result.count('ENV PIP_INDEX_URL=') == 2
    assert 'FROM docker.1ms.run/library/ubuntu:24.04' in result


def test_multiline_from_and_internal_stage_alias():
    source = 'FROM \\\n python:3.12-slim AS base\nFROM base AS final\n'
    result = _dockerfile_with_mirrors(source)
    assert 'docker.1ms.run/library/python:3.12-slim AS base' in result
    assert 'FROM base AS final' in result
    assert 'library/base' not in result
    assert result.count('ENV PIP_INDEX_URL=') == 1


def test_escape_directive_and_comments_in_continuation():
    run = 'RUN python -c "`\n# comment\n\nfrom pathlib import Path; print(Path())"\n'
    result = _dockerfile_with_mirrors('# escape=`\nFROM python:3.12-slim\n' + run)
    assert result.endswith(run)
    assert result.count('ENV PIP_INDEX_URL=') == 1


def test_multiple_heredocs_and_tab_stripping():
    body = 'RUN cat <<A <<-B\nFROM python:3\nA\n\tFROM ubuntu:24\n\tB\n'
    result = _dockerfile_with_mirrors('FROM alpine:3\n' + body + 'FROM scratch\n')
    assert body in result
    assert result.count('ENV PIP_INDEX_URL=') == 1
    assert result.endswith('FROM scratch\n')


def test_huggingface_downloads_preserve_pinned_paths(monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_HF_MIRROR', 'https://hf.example/')
    source = ('FROM python:3.12-slim\n'
              'ARG HF_BASE=https://huggingface.co/datasets/org/data/resolve/pinned-revision\n'
              'RUN curl -fL "${HF_BASE}/input/file.tar" -o /tmp/file.tar\n'
              'ENV HF_ENDPOINT=https://private.example\n')
    result = _dockerfile_with_mirrors(source)
    assert 'HF_ENDPOINT=https://hf.example' in result
    assert 'https://hf.example/datasets/org/data/resolve/pinned-revision' in result
    assert 'ENV HF_ENDPOINT=https://private.example' in result
    assert 'curl -fL "${HF_BASE}/input/file.tar"' in result


def test_hub_config_and_compose_preserve_explicit_endpoints(tmp_path):
    source = tmp_path / 'source'
    env = source / 'environment'
    env.mkdir(parents=True)
    (source / 'task.toml').write_text('[environment.env]\nHF_ENDPOINT="https://private.example"\n')
    (env / 'compose.yaml').write_text('services:\n  a:\n    environment:\n      - HF_ENDPOINT=https://private.example\n  b:\n    environment: {}\n')
    staged = stage_task(source, tmp_path / 'staged')
    assert tomllib.loads((staged / 'task.toml').read_text())['environment']['env']['HF_ENDPOINT'] == 'https://private.example'
    services = yaml.safe_load((staged / 'environment/compose.yaml').read_text())['services']
    assert services['a']['environment'].count('HF_ENDPOINT=https://private.example') == 1
    assert not any(v.startswith('HF_ENDPOINT=https://hf-mirror') for v in services['a']['environment'])
    assert services['b']['environment']['HF_ENDPOINT'] == 'https://hf-mirror.com'


def test_heredoc_urls_and_custom_hosts_are_not_rewritten():
    body = 'RUN <<EOF\nhttps://huggingface.co/datasets/example/data\nEOF\n'
    result = _dockerfile_with_mirrors('FROM alpine:3\n' + body + 'ARG URL=https://huggingface.co.example/data\n')
    assert body in result
    assert 'https://huggingface.co.example/data' in result


def test_mirrors_false_preserves_original_task(tmp_path):
    source = tmp_path / 'task'
    source.mkdir()
    assert stage_task(source, tmp_path / 'unused', mirrors=False) == source
    assert not (tmp_path / 'unused').exists()


def test_uv_uses_package_mirror_and_preserves_later_override(monkeypatch):
    monkeypatch.setenv('COSMOSFORGE_PYPI_MIRROR', 'https://mirror.example/simple')
    source = ('FROM ubuntu:24.04\n'
              'RUN uv venv /opt/venv && \\\n    uv pip install numpy==2.0.0\n')
    result = _dockerfile_with_mirrors(source)
    assert 'ENV UV_INDEX_URL=https://mirror.example/simple\n' in result
    assert result.endswith(source.split('\n', 1)[1])
    explicit = source.replace('RUN uv', 'ENV UV_INDEX_URL=https://private.example/simple\nRUN uv')
    result = _dockerfile_with_mirrors(explicit)
    assert result.index('UV_INDEX_URL=https://mirror') < result.index('UV_INDEX_URL=https://private')
    assert 'UV_INDEX_URL' not in _dockerfile_with_mirrors('FROM python:3.12\nRUN pip install numpy\n')


def test_asset_downloader_mirrors_preserve_original_and_lock(tmp_path):
    source = tmp_path / 'task'
    script = 'url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"\n'
    for directory in ('environment', 'tests'):
        path = source / directory
        path.mkdir(parents=True)
        (path / 'fetch_assets.py').write_text(script)
        (path / 'assets.lock.json').write_text('{"revision": "pinned", "sha256": "unchanged"}')
    staged = stage_task(source, tmp_path / 'staged')
    for directory in ('environment', 'tests'):
        assert (source / directory / 'fetch_assets.py').read_text() == script
        assert (staged / directory / 'fetch_assets.py').read_text() == script.replace('https://huggingface.co/', 'https://hf-mirror.com/')
        assert (source / directory / 'assets.lock.json').read_bytes() == (staged / directory / 'assets.lock.json').read_bytes()


def test_rust_and_julia_build_downloads_use_mirrors():
    result = _dockerfile_with_mirrors('FROM ubuntu:24.04\n'
        'RUN curl https://sh.rustup.rs | sh -s -- -y --default-toolchain 1.90.0\n'
        'RUN curl https://julialang-s3.julialang.org/bin/linux/x64/1.10/julia-1.10.10-linux-x86_64.tar.gz\n')
    assert 'RUSTUP_DIST_SERVER=https://mirrors.tuna.tsinghua.edu.cn/rustup' in result
    assert 'RUSTUP_UPDATE_ROOT=https://mirrors.tuna.tsinghua.edu.cn/rustup/rustup' in result
    assert '--default-toolchain 1.90.0' in result
    assert 'sparse+https://mirrors.sjtug.sjtu.edu.cn/crates.io-index/' in result
    assert 'git-fetch-with-cli = true' in result
    assert 'url.https://gh-proxy.com/https://github.com/.insteadOf https://github.com/' in result
    assert 'https://mirrors.sjtug.sjtu.edu.cn/julia-releases/bin/linux/x64/1.10/julia-1.10.10-linux-x86_64.tar.gz' in result


def test_git_requirements_preserve_pinned_revision_and_upload(tmp_path):
    source = tmp_path / 'task'
    requirements = source / 'tests/requirements.txt'
    requirements.parent.mkdir(parents=True)
    content = 'qsm-ci @ git+https://github.com/QSMxT/QSM-CI@cd74cd785266c0560146fce2b843a69fe11b58ad\n'
    requirements.write_text(content)
    staged = stage_task(source, tmp_path / 'staged')
    assert requirements.read_text() == content
    assert (staged / 'tests/requirements.txt').read_text() == content.replace('git+https://github.com/', 'git+https://gh-proxy.com/https://github.com/')


@pytest.mark.parametrize("certs", [True, False])
def test_debian_https_requires_ca_bundle(tmp_path, monkeypatch, certs):
    monkeypatch.delenv("COSMOSFORGE_APT_MIRROR", raising=False)
    source = tmp_path / "sources.list"
    source.write_text("deb http://deb.debian.org/debian bookworm main\n"
                      "deb https://security.debian.org/debian-security bookworm-security main\n")
    ca = tmp_path / "ca.pem"
    if certs:
        ca.write_text("test")
    staged = _dockerfile_with_mirrors("FROM python:3.12-slim\nRUN apt-get update\n")
    cmd = next(line[4:] for line in staged.splitlines() if line.startswith("RUN for f"))
    cmd = cmd.replace("/etc/apt", str(tmp_path)).replace("/etc/ssl/certs/ca-certificates.crt", str(ca))
    subprocess.run(["sh", "-ec", cmd], check=True)
    text = source.read_text()
    if certs:
        assert text.count("https://mirrors.tuna.tsinghua.edu.cn/") == 2
    else:
        assert "http://mirrors.aliyun.com/debian " in text
        assert "https://mirrors.aliyun.com/debian-security " in text
