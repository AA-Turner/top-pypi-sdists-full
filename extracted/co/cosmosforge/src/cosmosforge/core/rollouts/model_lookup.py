"""Share Harbor's model metadata and pricing imports across isolated runners."""

import json
import logging
import os
import socket
import socketserver
import tempfile
import threading
from contextlib import contextmanager
from functools import lru_cache
from types import SimpleNamespace

_SOCKET = "COSMOSFORGE_MODEL_SOCKET"
_log = logging.getLogger(__name__)


def _lookup(operation, *args):
    from harbor.agents import agent_auth_resolution as auth

    if operation == "parse":
        return auth.parse_model_name(*args)
    if operation == "provider":
        return auth._is_litellm_provider(*args)
    agent = SimpleNamespace(logger=_log, model_name=None)
    if operation == "codex":
        from harbor.agents.installed.codex import Codex
        return Codex._compute_cost_from_pricing(agent, *args)
    if operation == "claude":
        from harbor.agents.installed.claude_code import ClaudeCode
        steps = [SimpleNamespace(model_name=model, metrics=SimpleNamespace(**usage, cost_usd=None))
                 for model, usage in args[0]]
        total = ClaudeCode._estimate_step_costs(agent, steps)
        return total, [step.metrics.cost_usd for step in steps]
    raise ValueError(operation)


class _Handler(socketserver.StreamRequestHandler):
    timeout = 5

    def handle(self):
        try:
            request = json.loads(self.rfile.readline(2**20))
            self.wfile.write(json.dumps(_lookup(*request)).encode())
        except (OSError, ValueError, TypeError, ImportError, AttributeError):
            _log.warning("Shared Harbor model lookup failed", exc_info=True)


@contextmanager
def serve():
    with tempfile.TemporaryDirectory(prefix="cf-model-") as directory:
        path = os.path.join(directory, "lookup.sock")
        with socketserver.UnixStreamServer(path, _Handler) as server:
            server.socket.listen(128)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            os.environ[_SOCKET] = path
            try:
                yield
            finally:
                os.environ.pop(_SOCKET, None)
                server.shutdown()


def install():
    """Only adapt the Harbor CLI child. Standalone runs use Harbor directly."""
    path = os.environ.get(_SOCKET)
    if not path:
        return

    from harbor.agents import agent_auth_resolution as auth, base, factory
    from harbor.agents.installed import codex, claude_code

    original_parse = auth.parse_model_name
    original_provider = auth._is_litellm_provider
    original_cost = codex.Codex._compute_cost_from_pricing
    original_steps = claude_code.ClaudeCode._estimate_step_costs

    def remote(*args):
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(15)
            client.connect(path)
            client.sendall(json.dumps(args).encode() + b"\n")
            with client.makefile("rb") as stream:
                return json.load(stream)

    @lru_cache(maxsize=128)
    def parse(model_name, *, skip_model_parsing=False):
        if skip_model_parsing:
            return original_parse(model_name, skip_model_parsing=True)
        try:
            return tuple(remote("parse", model_name))
        except (OSError, ValueError):
            return original_parse(model_name)

    @lru_cache(maxsize=128)
    def provider(name):
        try:
            return remote("provider", name)
        except (OSError, ValueError):
            return original_provider(name)

    def cost(self, prompt_tokens, completion_tokens, cached_tokens, cache_write_tokens, model_name=None):
        args = prompt_tokens, completion_tokens, cached_tokens, cache_write_tokens, model_name or self.model_name
        try:
            return remote("codex", *args)
        except (OSError, ValueError):
            return original_cost(self, *args)

    def estimate(self, steps):
        keys = ("cache_creation_input_tokens", "cache_read_input_tokens", "service_tier")
        usage = [(step.model_name, dict(prompt_tokens=m.prompt_tokens, completion_tokens=m.completion_tokens,
                                        cached_tokens=m.cached_tokens, extra={k: (m.extra or {}).get(k) for k in keys}))
                 for step in steps if (m := step.metrics) is not None]
        try:
            total, prices = remote("claude", usage)
        except (OSError, ValueError):
            return original_steps(self, steps)
        for m, price in zip((s.metrics for s in steps if s.metrics is not None), prices, strict=True):
            if price is not None:
                m.cost_usd = price
                m.extra = {**(m.extra or {}), "cost_source": "litellm_estimate"}
        return total

    # Installed agents bind the parser at import time, before Harbor preflight.
    for module in (auth, base, factory, codex, claude_code):
        module.parse_model_name = parse
    auth._is_litellm_provider = provider
    codex.Codex._compute_cost_from_pricing = cost
    claude_code.ClaudeCode._estimate_step_costs = estimate
