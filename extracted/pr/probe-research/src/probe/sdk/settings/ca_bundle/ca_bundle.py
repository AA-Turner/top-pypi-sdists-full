"""A saved sign-in's CA (`foundation/tls/server_ca.py`): saved with its address and key, and dropped with them."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterator, Mapping
from typing import Any

from probe.foundation.machine_slot import is_our_address
from probe.foundation.tls.server_ca import (
    CA_BUNDLE_ENV,
    CA_BUNDLE_KEY,
    CA_HOSTS_ENV,
    CERTIFICATES_KEY,
    SERVER_KEY,
    CaBundleError,
    get_host,
    make_ca_record,
    read_ca_file,
    to_ca_value,
)
from probe.foundation.tls.tls import load_cas

#: `--ca-bundle`'s value that forgets the saved one.
NO_CA_BUNDLE = "none"


def get_ca_certificates(server: str) -> str | None:
    """The CA certificates this process trusts `server` with, besides the public ones."""
    return dict(load_cas().by_host).get(get_host(server))


def get_job_ca_env(server: str | None, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """What a job on another machine needs beside PROBE_BASE_URL to trust `server`: the certificates themselves (a path
    means nothing there). {} for a server with none of its own, ours always."""
    certificates = dict(load_cas(environ).by_host).get(get_host(server))
    return {CA_BUNDLE_ENV: to_ca_value(certificates)} if certificates else {}


def get_named_ca_env(server: str | None) -> dict[str, str]:
    """`get_job_ca_env` where this process's own environment names the CA; {} where only the config holds one (it is
    read there each time, so a CA someone changes since is never overruled)."""
    return get_job_ca_env(server) if os.environ.get(CA_BUNDLE_ENV) else {}


def fit_ca_bundle(context: dict[str, Any], server: object) -> dict[str, Any]:
    """`context`, about to be saved for `server`, with the CA this process reached that server with, and without one
    saved for another server. `server` None: its address does not change, nor does its CA."""
    if not isinstance(server, str) or not server:
        return context
    record = context.get(CA_BUNDLE_KEY)
    if isinstance(record, Mapping) and get_host(record.get(SERVER_KEY)) != get_host(server):
        context.pop(CA_BUNDLE_KEY, None)
    certificates = get_ca_certificates(server)
    if certificates:
        context[CA_BUNDLE_KEY] = make_ca_record(certificates, server)
    return context


def get_saved_certificates(context: Mapping[str, Any]) -> str | None:
    """The CA certificates saved in one context."""
    record = context.get(CA_BUNDLE_KEY)
    found = record.get(CERTIFICATES_KEY) if isinstance(record, Mapping) else None
    return found if isinstance(found, str) and found else None


def forget_ca_bundle(server: str, name: str | None = None) -> None:
    """No saved sign-in for `server` keeps a CA any more (`name`: the context being changed): one left in another
    would still be trusted for it."""
    from ..settings import _change_context, load_file

    def drop(context: dict) -> dict:
        record = context.get(CA_BUNDLE_KEY)
        if isinstance(record, Mapping) and get_host(record.get(SERVER_KEY)) == get_host(server):
            context.pop(CA_BUNDLE_KEY)
        return context

    contexts = load_file().get("contexts")
    if isinstance(contexts, Mapping) and any(CA_BUNDLE_KEY in each for each in contexts.values() if isinstance(each, dict)):
        _change_context(name, drop, change_others=lambda others: [drop(each) for each in others.values()])


def use_ca_bundle(path: str | None, server: str) -> contextlib.AbstractContextManager[None]:
    """`use_ca_value` with the certificates in the file at `path` (None: with CA_BUNDLE_ENV's, when set).
    CaBundleError for a file that cannot be used, or for our own server."""
    if path is not None and is_our_address(server):
        raise CaBundleError(f"{server} is Probe's own server and needs no CA of yours: name your server with --base-url")
    return use_ca_value(os.environ.get(CA_BUNDLE_ENV) if path is None else to_ca_value(read_ca_file(path)), server)


@contextlib.contextmanager
def use_ca_value(value: str | None, server: str) -> Iterator[None]:
    """Until the block ends, `server` is trusted with CA_BUNDLE_ENV's `value` too, by this process and all it starts."""
    if not value:
        yield
        return
    before = {name: os.environ.get(name) for name in (CA_BUNDLE_ENV, CA_HOSTS_ENV)}
    os.environ.update({CA_BUNDLE_ENV: value, CA_HOSTS_ENV: get_host(server)})
    try:
        yield
    finally:
        for name, old in before.items():
            os.environ.pop(name, None)
            if old is not None:
                os.environ[name] = old
