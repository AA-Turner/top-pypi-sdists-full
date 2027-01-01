"""One expiring probe lease per provider, no network I/O under the queue lock."""

import os
import time

import httpx

from cosmosforge.core.providers import health
from .providers import MODELS, NAMES, locked
from cosmosforge.core.providers import deepseek as ds


def check(name, reason):
    model = MODELS[name]
    try:
        key, base = ds.messages_settings(model)
        secret = os.environ[key]
        balance = name == "deepseek" and reason == "balance"
        if balance:
            response = httpx.get("https://api.deepseek.com/user/balance",
                                 headers={"Authorization": "Bearer " + secret}, timeout=8)
        else:
            response = httpx.post(base + "/messages", timeout=12,
                                  headers={"x-api-key": secret, "anthropic-version": "2023-06-01"},
                                  json={"model": model, "max_tokens": 1,
                                        "messages": [{"role": "user", "content": "OK"}]})
        if response.status_code != 200:
            return health.classify(f"HTTP {response.status_code}") or "transport"
        body = response.json()
        if balance:
            return None if body.get("is_available") is True else "balance"
        return None if body.get("type") == "message" else "transport"
    except (httpx.HTTPError, ValueError, AttributeError, KeyError):
        return "transport"


def probe(name, force=False):
    with locked() as (_, data):
        p = data[name]
        now = time.time()
        if p["state"] == "disabled":
            return
        if p["state"] == "probing" and p["until"] > now:
            return
        if not force and (not p.get("until") or p["until"] > now):
            return
        p.update(state="probing", until=now + 45)
        reason = p.get("reason")
    fault = check(name, reason)
    with locked() as (_, data):
        p = data[name]
        if p["state"] != "probing" or p["until"] != now + 45:
            return
        if fault:
            health.failure(p, fault, time.time(), probe=True)
        else:
            health.recovered(p, time.time())


def reconcile():
    if os.getenv("COSMOSFORGE_DATABASE_URL"):
        for name in NAMES:
            probe(name)
