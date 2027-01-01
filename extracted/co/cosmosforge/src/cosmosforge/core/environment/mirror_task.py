"""Stage Harbor tasks with proxy settings or optional legacy build mirrors."""

from __future__ import annotations

import os
import re
import shlex
import tomllib
from pathlib import Path

import yaml

from cosmosforge import config
from cosmosforge.core.images.upstream.instructions import instructions as _docker_instructions
from cosmosforge.core.environment.download_proxy import configure_compose, configure_task, proxy_env
from cosmosforge.core.environment.harbor_task import (
    copy_task, normalize_task_config, stage_harbor_task, write_task_config,
)

_PYTORCH_WHEELS = re.compile(r"https?://download(?:-r2)?\.pytorch\.org/whl(?=/|[\s\"'?#]|$)")
_CIFAR_URL = re.compile(r"https?://(?:www\.cs\.toronto\.edu/~kriz|cave\.cs\.toronto\.edu/kriz)"
                        r"/(?=cifar-(?:10|100)-python\.tar\.gz\b)")
_TORCHVISION_IMPORT = re.compile(r'\bpython(?:3(?:\.\d+)?)?\s+-c\s+"import torchvision\.datasets '
                                 r'as (?P<module>[A-Za-z_]\w*); ')
VISION_CACHE_CONTEXT = "cf-vision-archives"
VISION_CACHE_MOUNT = "/tmp/cf-vision-archives"


def vision_cache():
    path = os.environ.get("COSMOSFORGE_VISION_DATASET_CACHE")
    candidates = [Path(path)] if path else sorted(
        (config.SERVER_ROOT / "runtime-assets").glob("vision-datasets.*"), reverse=True)
    required = {
        "cifar": ("cifar-10-python.tar.gz", "cifar-100-python.tar.gz"),
        "mnist": ("train-images-idx3-ubyte.gz", "train-labels-idx1-ubyte.gz",
                  "t10k-images-idx3-ubyte.gz", "t10k-labels-idx1-ubyte.gz"),
    }
    for candidate in candidates:
        if candidate.is_dir() and all((candidate / folder / name).is_file()
                                      for folder, names in required.items() for name in names):
            return candidate
    return None


def _mirror_values() -> tuple[str, str, str, str]:
    return (os.environ.get("COSMOSFORGE_DOCKER_MIRROR", "docker.1ms.run").rstrip("/"),
            os.environ.get("COSMOSFORGE_PYPI_MIRROR", "https://pypi.tuna.tsinghua.edu.cn/simple"),
            os.environ.get("COSMOSFORGE_NPM_MIRROR", "https://registry.npmmirror.com"),
            os.environ.get("COSMOSFORGE_APT_MIRROR", "mirrors.aliyun.com"))


def _ubuntu_apt_mirror() -> str:
    return os.environ.get("COSMOSFORGE_UBUNTU_APT_MIRROR", "mirrors.aliyun.com")


def _apt_mirror_instruction(debian: str, ubuntu: str, *, prefer_https=False) -> str:
    # Match the repository URI rather than inferring the distribution from a tag.
    # Keep the archive path (including debian-security and ubuntu-ports).
    expressions = []
    for hosts, mirror in (
        (r"(deb|security)\.debian\.org", debian),
        (r"(([a-z0-9-]+\.)?archive|security|ports)\.ubuntu\.com", ubuntu),
    ):
        if mirror:
            replacement = mirror.replace("\\", "\\\\").replace("&", r"\&").replace("@", r"\@")
            expressions.append("-e " + shlex.quote(rf"s@(https?://){hosts}/@\1{replacement}/@g"))
    if not expressions:
        return ""
    command = "sed -i -E " + " ".join(expressions) + ' "$f"'
    if prefer_https and debian and "COSMOSFORGE_APT_MIRROR" not in os.environ:
        # Only Debian changes. A minimal base may need HTTP to install its CA
        # bundle. Preserve the original scheme for that bootstrap path.
        secure = [r"-e 's@https?://(deb|security)\.debian\.org/@https://mirrors.tuna.tsinghua.edu.cn/@g'",
                  *expressions[1:]]
        command = ("if [ -s /etc/ssl/certs/ca-certificates.crt ]; then sed -i -E "
                   + " ".join(secure) + ' "$f"; else ' + command + "; fi")
    return (
        "RUN for f in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do "
        'if [ -f "$f" ]; then ' + command + "; fi; done\n"
    )


def _hf_endpoint() -> str:
    return os.environ.get("COSMOSFORGE_HF_MIRROR", "https://hf-mirror.com").rstrip("/")


def _pytorch_endpoint() -> str:
    return os.environ.get("COSMOSFORGE_PYTORCH_MIRROR",
                          "https://mirrors.sjtug.sjtu.edu.cn/pytorch-wheels").rstrip("/")


def _mirror_pytorch(source: str) -> str:
    endpoint = _pytorch_endpoint()
    return _PYTORCH_WHEELS.sub(lambda _: endpoint, source) if endpoint else source


def _replace_pypi_index(header: str, index: str, endpoint: str) -> str:
    pattern = (r"((?<![\w-])(?:PIP_INDEX_URL|UV_INDEX_URL)\s*=\s*"
               r"|(?<![\w-])--(?:extra-)?index-url(?:[ \t]+|=))"
               r"([\"']?)" + re.escape(index.rstrip("/")) + r"/?(?=$|[\s\"';&])")
    return re.sub(pattern, lambda match: match[1] + match[2] + endpoint, header)


def _mirror_datasets(header: str, *, cache=None) -> str:
    endpoint = os.environ.get("COSMOSFORGE_CIFAR_MIRROR",
                              "https://dataset.bj.bcebos.com/cifar").rstrip("/")
    if endpoint:
        header = _CIFAR_URL.sub(lambda _: endpoint + "/", header)
    match = _TORCHVISION_IMPORT.search(header)
    if not match:
        return header
    module = match["module"]
    command = header[match.end():].split('"', 1)[0]
    # torchvision keeps the URL on the dataset class. It still validates the archive.
    overrides = "".join(
        f"{module}.CIFAR{size}.url = '{endpoint}/cifar-{size}-python.tar.gz'; "
        for size in (10, 100)
        if endpoint and re.search(rf"\b{module}\.CIFAR{size}\(", command)
        and not re.search(rf"\b{module}\.CIFAR{size}\.url\s*=", command)
    )
    mnist = os.environ.get("COSMOSFORGE_MNIST_MIRROR",
                           "https://dataset.bj.bcebos.com/mnist").rstrip("/")
    if (mnist and re.search(rf"\b{module}\.MNIST\(", command)
            and not re.search(rf"\b{module}\.MNIST\.mirrors\s*=", command)):
        overrides += f"{module}.MNIST.mirrors = ['{mnist}/'] + {module}.MNIST.mirrors; "
    copies = []
    if cache:
        calls = re.findall(rf"\b{module}\.(CIFAR10|CIFAR100|MNIST)\(root='(/[a-zA-Z0-9/_.-]+)',\s*"
                           r"download=True\)", command)
        for dataset, root in calls:
            source = cache / ("mnist" if dataset == "MNIST" else "cifar")
            archives = (("train-images-idx3-ubyte.gz", "train-labels-idx1-ubyte.gz",
                         "t10k-images-idx3-ubyte.gz", "t10k-labels-idx1-ubyte.gz") if dataset == "MNIST"
                        else (f"cifar-{dataset.removeprefix('CIFAR')}-python.tar.gz",))
            if not all((source / name).is_file() for name in archives):
                continue
            destination = root.rstrip("/") + ("/MNIST/raw" if dataset == "MNIST" else "")
            copies.append(f"_cf_os.makedirs('{destination}', exist_ok=True); ")
            for name in archives:
                cached = f"{VISION_CACHE_MOUNT}/{source.name}/{name}"
                copies.append(f"_cf_shutil.copyfile('{cached}', '{destination}/{name}'); ")
    if copies:
        overrides = "import os as _cf_os, shutil as _cf_shutil; " + "".join(copies) + overrides
    result = header[:match.end()] + overrides + header[match.end():]
    if copies:
        mount = f"--mount=type=bind,from={VISION_CACHE_CONTEXT},target={VISION_CACHE_MOUNT}"
        result = re.sub(r"^(\s*RUN\s+)", lambda m: m[1] + mount + " ", result, count=1, flags=re.I)
    return result


def _mirror_image(image: str, registry: str) -> str:
    if not registry or image.lower() == "scratch" or image.startswith(("$", "${")):
        return image
    # Docker cannot tag a fallback image under a digest. Preserve the original
    # reference locally so the daemon resolves the pinned manifest itself.
    if "@" in image and os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
        return image
    if image.startswith("public.ecr.aws/docker/library/"):
        image = image.removeprefix("public.ecr.aws/docker/")
    elif image.startswith("docker.io/"):
        image = image.removeprefix("docker.io/")
    elif "/" in image and ("." in image.split("/")[0] or ":" in image.split("/")[0]):
        return image
    if "/" not in image:
        image = f"library/{image}"
    return f"{registry}/{image}"


def _dockerfile_with_mirrors(source: str, *, dataset_cache=None) -> str:
    registry, pypi, npm, apt = _mirror_values()
    uses_apt = bool(re.search(r"\bapt(?:-get)?\s", source))
    uses_uv = any(re.match(r"^\s*RUN\s", instruction, re.I)
                  and re.search(r"\buv\s+(pip|sync|venv)\b", instruction)
                  for _, instruction, _ in _docker_instructions(source))
    output = []
    stages = set()
    pattern = re.compile(r"^(\s*FROM\s+(?:--platform=\S+\s+)?)(\S+)(.*)$", re.I)
    for original, instruction, body in _docker_instructions(source):
        match = pattern.match(instruction)
        if not match:
            # Keep task bodies intact; only replace public Hub download URLs
            # in actual Docker instructions (including continued RUN commands).
            if instruction:
                original = re.sub(r"https://huggingface\.co(?=/)", _hf_endpoint(), original)
                original = _mirror_pytorch(original)
                if re.match(r"^\s*(ARG|ENV|RUN)\s", instruction, re.I):
                    original = _replace_pypi_index(original, "https://pypi.org/simple", pypi)
                if not body and re.match(r"^\s*RUN\s", instruction, re.I):
                    original = _mirror_datasets(original, cache=dataset_cache)
                original = original.replace(
                    "https://julialang-s3.julialang.org/bin/",
                    "https://mirrors.sjtug.sjtu.edu.cn/julia-releases/bin/")
                if re.match(r"^\s*RUN\s", instruction, re.I) and "https://sh.rustup.rs" in instruction:
                    output.append("ENV RUSTUP_DIST_SERVER=https://mirrors.tuna.tsinghua.edu.cn/rustup "
                                  "RUSTUP_UPDATE_ROOT=https://mirrors.tuna.tsinghua.edu.cn/rustup/rustup\n")
            output.append(original + body)
            continue
        image = match.group(2)
        internal = image.lower() in stages
        mirrored = image if internal else _mirror_image(image, registry)
        output.append(f"{match.group(1)}{mirrored}{match.group(3)}\n")
        alias = re.search(r"\s+AS\s+(\S+)", match.group(3), re.I)
        if alias:
            stages.add(alias.group(1).lower())
        if internal or image.lower() == "scratch":
            continue
        output.append(f"ENV PIP_INDEX_URL={pypi} npm_config_registry={npm} "
                      f"HF_ENDPOINT={_hf_endpoint()}\n")
        if uses_uv:
            output.append(f"ENV UV_INDEX_URL={pypi}\n")
        base = image.lower().split("/")[-1].split("@", 1)[0].split(":", 1)[0]
        if "alpine" in image.lower():
            apk = os.environ.get("COSMOSFORGE_APK_MIRROR", "mirrors.aliyun.com")
            if apk:
                output.append(f"RUN sed -i {shlex.quote(f's@dl-cdn.alpinelinux.org@{apk}@g')} "
                              "/etc/apk/repositories\n")
        elif base in {"python", "debian", "ubuntu", "node"}:
            output.append(_apt_mirror_instruction(apt, _ubuntu_apt_mirror(), prefer_https=uses_apt))
    if "https://sh.rustup.rs" in source:
        # Configure runtime Cargo downloads after the original build so the
        # toolchain/data layers remain reusable. Lockfiles retain upstream IDs.
        output.append(
            "\nRUN mkdir -p /root/.cargo && printf '%s\\n' "
            "'[source.crates-io]' 'replace-with = \"sjtug\"' "
            "'[source.sjtug]' 'registry = \"sparse+https://mirrors.sjtug.sjtu.edu.cn/crates.io-index/\"' "
            "'[net]' 'git-fetch-with-cli = true' >> /root/.cargo/config.toml "
            "&& git config --global url.https://gh-proxy.com/https://github.com/.insteadOf https://github.com/\n"
        )
    return "".join(output)


def _mirror_env(pypi, npm):
    return {"PIP_INDEX_URL": pypi, "npm_config_registry": npm, "HF_ENDPOINT": _hf_endpoint()}


def _rewrite_config(data: dict, registry: str, pypi: str, npm: str) -> None:
    for key, value in data.items():
        if key == "docker_image" and isinstance(value, str):
            data[key] = _mirror_image(value, registry)
        for entry in value if isinstance(value, list) else (value,):
            if isinstance(entry, dict):
                _rewrite_config(entry, registry, pypi, npm)
    environment = data.get("environment")
    if isinstance(environment, dict):
        env = environment.setdefault("env", {})
        for name, value in _mirror_env(pypi, npm).items():
            env.setdefault(name, value)


def _rewrite_compose(data: dict, registry: str, pypi: str, npm: str) -> None:
    for service in data.get("services", {}).values():
        if not isinstance(service, dict):
            continue
        if isinstance(service.get("image"), str):
            service["image"] = _mirror_image(service["image"], registry)
        defaults = _mirror_env(pypi, npm)
        env = service.get("environment")
        if isinstance(env, dict):
            for name, value in defaults.items():
                env.setdefault(name, value)
        elif isinstance(env, list):
            names = {item.split("=", 1)[0] for item in env if isinstance(item, str)}
            env.extend(f"{name}={value}" for name, value in defaults.items() if name not in names)
        else:
            service["environment"] = defaults


def stage_task(task_dir: Path, destination: Path, mirrors: bool = True, *, dataset_cache=None) -> Path:
    proxy = bool(proxy_env())
    mirrors = mirrors and os.environ.get("COSMOSFORGE_USE_MIRRORS", "1") != "0" and not proxy
    if not mirrors and not proxy:
        return stage_harbor_task(task_dir, destination)

    copy_task(task_dir, destination)
    registry, pypi, npm, _ = _mirror_values()
    config = destination / "task.toml"
    if config.is_file():
        data = tomllib.loads(config.read_text())
        normalize_task_config(data)
        if proxy:
            configure_task(data)
        else:
            _rewrite_config(data, registry, pypi, npm)
        write_task_config(config, data)
    for source in task_dir.rglob("Dockerfile*") if mirrors else ():
        if not source.is_file() or not ({"environment", "tests"} & set(source.relative_to(task_dir).parts)):
            continue
        target = destination / source.relative_to(task_dir)
        target.unlink()
        target.write_text(_dockerfile_with_mirrors(source.read_text(), dataset_cache=dataset_cache))
    # Build-time asset downloaders may use urllib rather than the Hub SDK,
    # which means HF_ENDPOINT alone cannot redirect their literal public URLs.
    for directory in ("environment", "tests") if mirrors else ():
        for requirements in (task_dir / directory).rglob("requirements*.txt"):
            if not requirements.is_file() or requirements.is_symlink():
                continue
            original_requirements = requirements.read_text()
            mirrored_requirements = _mirror_pytorch(original_requirements).replace(
                "git+https://github.com/", "git+https://gh-proxy.com/https://github.com/")
            if mirrored_requirements != original_requirements:
                target = destination / requirements.relative_to(task_dir)
                target.unlink()
                target.write_text(mirrored_requirements)
        source = task_dir / directory / "fetch_assets.py"
        if not source.is_file() or source.is_symlink():
            continue
        original = source.read_text()
        rewritten = re.sub(r"https://huggingface\.co(?=/)", _hf_endpoint(), original)
        if rewritten != original:
            target = destination / directory / source.name
            target.unlink()
            target.write_text(rewritten)
    for source in task_dir.rglob("*"):
        if source.name not in {"docker-compose.yaml", "docker-compose.yml", "compose.yaml", "compose.yml"}:
            continue
        if not ({"environment", "tests"} & set(source.relative_to(task_dir).parts)):
            continue
        data = yaml.safe_load(source.read_text())
        if not isinstance(data, dict):
            continue
        if proxy:
            configure_compose(data)
        else:
            _rewrite_compose(data, registry, pypi, npm)
        target = destination / source.relative_to(task_dir)
        target.unlink()
        target.write_text(yaml.safe_dump(data, sort_keys=False))
    return destination
