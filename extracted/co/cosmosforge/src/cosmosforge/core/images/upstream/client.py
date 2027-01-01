"""Give each Docker solve a private Buildx local-source identity."""

import os
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def isolated_client(env):
    # A shared .buildNodeID can reuse files by size and mtime across unrelated
    # contexts. Uploaded archives commonly give all files the Unix epoch.
    # Keep the selected Docker engine, named builders and daemon layer cache.
    client = dict(os.environ if env is None else env)
    docker = Path(client.get("DOCKER_CONFIG") or Path.home() / ".docker")
    source = Path(client.get("BUILDX_CONFIG") or docker / "buildx")
    with TemporaryDirectory(prefix="cf-buildx-") as directory:
        target = Path(directory)
        for name in ("instances", "defaults", "current", "certs"):
            path = source / name
            if path.is_dir():
                shutil.copytree(path, target / name, symlinks=True)
            elif path.is_file():
                shutil.copy2(path, target / name)
        client["BUILDX_CONFIG"] = directory
        yield client
