"""Publish task images using operator-owned credentials and verified TLS."""

import fcntl
import re
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep

from cosmosforge.core.images.auth.publication import RegistryPushInterrupted
from cosmosforge.core.images.auth.publication import publish as push
from cosmosforge.core.images.builder import clean_env, run
from cosmosforge.core.images.remote import telemetry


@contextmanager
def _push_slot(helpers, log, deadline):
    while monotonic() < deadline:
        for helper in helpers:
            with Path(helper).with_name("push.lock").open("a") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield helper, lock.fileno()
                return
        sleep(2)
    with log.open("a") as stream:
        stream.write("Timed out waiting for a registry push slot\n")
    raise TimeoutError(f"Timed out waiting for a registry push slot; see {log}")


def publish(image, identity, owner, registry, output, *, env=None):
    with telemetry.phase("Publishing to registry", output / "push.log"):
        return _publish(image, identity, owner, registry, output, env=env)


def _publish(image, identity, owner, registry, output, *, env=None):
    account = registry.get("owners", {}).get(owner)
    if not account:
        raise ValueError(f"No registry publication credentials configured for owner {owner}")
    prefix = account["prefix"].strip("/")
    if not re.fullmatch(r"[a-z0-9][a-z0-9/_.-]*", prefix) or ".." in prefix:
        raise ValueError("Invalid operator registry prefix")
    helpers = registry.get("publish_helpers")
    if not helpers and (helper := registry.get("publish_helper")):
        helpers = [helper]
    if env is not None and not helpers:
        raise ValueError("Remote image publication requires a registry push helper")
    env = clean_env() if env is None else env
    if helpers:
        repository = f"{prefix}:{identity}"
        log = output / "push.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as stream:
            stream.write(f"Waiting for the registry push lock for {repository}\n")
        for attempt in range(2):
            try:
                with _push_slot(helpers, log, monotonic() + 5400) as (helper, slot_fd):
                    with log.open("a") as stream:
                        stream.write(f"Starting registry push via {Path(helper).parent.name}\n")
                    push(helper, image, repository, log, env, lock_fd=slot_fd,
                         refresh_auth=registry.get("refresh_auth_on_push_failure") is True)
                return f'{registry["pull"]}/{repository}'
            except RegistryPushInterrupted as exc:
                with log.open("a") as stream:
                    stream.write(f"{exc}\n")
                    if attempt == 0:
                        stream.write("Released registry push slot; retrying in 5s\n")
                if attempt:
                    raise
                sleep(5)
    fields = dict(tuple(part.strip() for part in line.split("=", 1))
                  for line in Path(account["credentials"]).read_text().splitlines() if "=" in line)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cf-publish-") as temporary:
        directory = Path(temporary)
        auth = directory / "auth.json"
        auth.touch(mode=0o600)
        auth.write_text("{}")
        certs = directory / "certs"
        certs.mkdir()
        (certs / "ca.crt").symlink_to(Path(registry["ca"]).resolve())
        login = subprocess.run(
            ["skopeo", "login", "--authfile", str(auth), "--cert-dir", str(certs),
             "--username", fields["username"].strip(), "--password-stdin", registry["push"]],
            input=fields["password"].strip() + "\n", text=True, capture_output=True, env=env, timeout=30, check=False)
        if login.returncode:
            raise RuntimeError("Zhongwei registry authentication failed")
        archive = directory / "image.tar"
        run(["docker", "save", "-o", str(archive), image], output / "save.log", timeout=600)
        digest = directory / "digest"
        repository = prefix + "/cf-" + identity
        run(["skopeo", "copy", "--format", "oci", "--dest-authfile", str(auth),
             "--dest-cert-dir", str(certs), "--digestfile", str(digest),
             "docker-archive:" + str(archive), "docker://" + registry["push"] + "/" + repository + ":v1"],
            output / "push.log", env=env, timeout=1800)
        return registry["pull"] + "/" + repository + "@" + digest.read_text().strip()
