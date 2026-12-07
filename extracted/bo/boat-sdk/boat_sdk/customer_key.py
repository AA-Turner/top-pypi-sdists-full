
"""Customer-held keys: https://docs.boat.dev/security/customer-held-keys

    from boat_sdk.customer_key import use_customer_key
    use_customer_key(api_client, open("customer-key.txt").read())

Every call made through `api_client` then answers `428 key_required`, and opens
`customerKeyWraps`, with the private key HERE, and sends the request again with
only the data keys it needs. The private key is never sent.

After a create, resume or fork, the sandbox's data keys go from HERE to its new VM
in the background (sealed to the VM, owner_relay.py). To wait for them:
`api_client.deliver_sealed_keys(sandbox_id)`.
"""
import base64
import json
import logging
import re
import threading
from concurrent.futures import Future

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pyrage import decrypt, x25519

from boat_sdk.owner_relay import deliver_sealed_keys as deliver_keys

# Per-sandbox calls boat serves by asking the sandbox's machine (same list as ownerRouting.ts).
_MACHINE_ROUTE = re.compile(
    r"/sandboxes/[^/]+/(commands(/\d+(/stream)?)?|processes|files(/[^?]*)?|prompt|steer|interrupt|desktop|browser|host|sshkey|ssh-private-key|artifacts)$"
)


def _identity(private_key: str):
    for line in private_key.splitlines():
        line = line.strip()
        if line.startswith("AGE-SECRET-KEY-1"):
            return x25519.Identity.from_str(line)
    raise ValueError("not an age private key (AGE-SECRET-KEY-1...)")


_ENVELOPE = re.compile(r"^bk1\.(kw_[0-9A-Za-z]{22})\.([A-Za-z0-9_-]+)$")


def _open_envelope(text, keys):
    """A `bk1.` value sealed with a data key this process holds (AES-256-GCM, AAD `bk1.<wrap id>`)."""
    m = _ENVELOPE.match(text)
    key = keys.get(m.group(1)) if m else None
    if not m or key is None:
        return None
    body = base64.urlsafe_b64decode(m.group(2) + "=" * (-len(m.group(2)) % 4))
    return AESGCM(key).decrypt(body[:12], body[12:], f"bk1.{m.group(1)}".encode()).decode()


def _open_tree(value, keys):
    """Every sealed value (`bk1.` text, `{"$sealedJson"}` value) it has a key for, opened."""
    if isinstance(value, str):
        if _ENVELOPE.match(value):
            plain = _open_envelope(value, keys)
            return value if plain is None else plain
        return value
    if isinstance(value, list):
        return [_open_tree(v, keys) for v in value]
    if isinstance(value, dict):
        if len(value) == 1 and isinstance(value.get("$sealedJson"), str):
            plain = _open_envelope(value["$sealedJson"], keys)
            return value if plain is None else json.loads(plain)
        return {k: _open_tree(v, keys) for k, v in value.items()}
    return value


def _fill_sealed_logs(out):
    """A command log read of a sandbox owned by the key: `data` is empty and the output is in
    `chunks` (opened above). Fill `data` with it, from `offset`, as for any other sandbox."""
    chunks = out.get("chunks") if isinstance(out, dict) else None
    if not isinstance(chunks, list) or out.get("data") != "" or not isinstance(out.get("offset"), int):
        return
    if any(not isinstance(c.get("data"), str) or _ENVELOPE.match(c["data"]) for c in chunks):
        return
    raw = "".join(c["data"] for c in chunks).encode()
    skip = max(0, out["offset"] - chunks[0]["offset"]) if chunks else 0
    text = raw[skip:].decode(errors="replace")
    out["data"] = base64.b64encode(text.encode()).decode() if out.get("encoding") == "base64" else text


def use_customer_key(api_client, private_key: str, root_signers=None):
    """`root_signers`: the boat root key to trust (allowed_signers text; default: production)."""
    identity = _identity(private_key)
    opened = {}
    original = api_client.call_api

    def data_key(wrap):
        if wrap["id"] not in opened:
            opened[wrap["id"]] = decrypt(base64.b64decode(wrap["wrapped"]), [identity])
        return opened[wrap["id"]]

    def open_here(response):
        # What is still sealed in an answer (values a sandbox owned by your key sealed itself:
        # history, messages): opened HERE with your key; that data key never goes to boat.
        if b'"customerKeyWraps"' not in (response.data or b""):
            return response
        body = json.loads(response.data)
        keys = {w["id"]: data_key(w) for w in body.get("customerKeyWraps") or []}
        out = _open_tree(body, keys)
        out.pop("customerKeyWraps", None)
        _fill_sealed_logs(out)
        response.data = json.dumps(out).encode()
        return response

    def grant(wraps):
        keys = {}
        # A localOnly key (sealed on a sandbox owned by the key) never goes to boat.
        for wrap in [w for w in wraps if not w.get("localOnly")]:
            keys[wrap["id"]] = base64.b64encode(data_key(wrap)).decode()
        raw = json.dumps({"keys": keys}).encode()
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    def again(method, url, header_params, body, post_params, _request_timeout, wraps):
        headers = dict(header_params or {})
        headers["Boat-Key-Grant"] = grant(wraps)
        return original(method, url, header_params=headers, body=body, post_params=post_params, _request_timeout=_request_timeout)

    state = {"key_on": None}

    def key_on(org, header_params, url):
        # Per owner: the personal account, or the organization an environment write names
        # (?org=): an organization's environment follows the organization's key. A sandbox's env
        # and files follow the creator's personal key (as the backend checks them): org is None.
        # Pinned once seen: a later "off" from the API is not believed here (only `boat key off`
        # with the key file, then a new use_customer_key, starts over).
        slot = org or ""
        pinned = state.setdefault("key_on_for", {})
        if pinned.get(slot):
            return True
        base = url.split("/api/")[0]
        answer = original("GET", base + "/api/boat/account/key" + (f"?org={org}" if org else ""), header_params=dict(header_params or {}))
        answer.read()
        # A status that cannot be read refuses the write: never sent in the clear on a guess.
        if getattr(answer, "status", 200) != 200:
            raise PermissionError(f"could not read the key status (HTTP {answer.status}); nothing was sent")
        status = json.loads(answer.data or b"{}")
        public = (status.get("key") or {}).get("publicKey")
        if status.get("enabled") and public and public != str(identity.to_public()):
            raise PermissionError("this key is not the one this account or organization uses; nothing was sent")
        pinned[slot] = bool(status.get("enabled"))
        return pinned[slot]

    # Every base the API answers on: /api/box, /api/boat, /api/v1 (the documented one).
    _ENV_WRITE = re.compile(r"/api(/(box|boat))?(/v1)?/(environments/[^/]+|secrets)$")
    _BOX_WRITE = re.compile(r"/api(/(box|boat))?(/v1)?/(sandboxes|boxes)(/[^/]+/(resume|fork))?$")

    def seal_fields(method, url, header_params, body):
        """With the key on, environment values and a sandbox's env / files are sealed HERE
        before they are sent (backend api/box/clientSealed.ts)."""
        if method in ("GET", "HEAD") or body is None:
            return body
        parsed = json.loads(body) if isinstance(body, (str, bytes)) else body
        if not isinstance(parsed, dict):
            return body
        path = url.split("?")[0]
        env_write, box_write = _ENV_WRITE.search(path), _BOX_WRITE.search(path)
        if not env_write and not box_write:
            return body

        def plain(v):
            if isinstance(v, str):
                return v != "" and not _ENVELOPE.match(v)
            if isinstance(v, list):
                return len(v) > 0
            return isinstance(v, dict) and not isinstance(v.get("$sealedJson"), str)

        fields = [f for f in (("envContents", "secretFiles") if env_write else ("env", "files")) if f in parsed and plain(parsed[f])]
        org_match = re.search(r"[?&]org=([^&]+)", url) if env_write else None
        org = org_match.group(1) if org_match else None
        if not fields or not key_on(org, header_params, url):
            return body
        import hashlib
        import hmac
        import os
        from pyrage import encrypt
        public = identity.to_public()
        alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        data_key = os.urandom(32)
        wrap_id = "kw_" + "".join(alphabet[b % 62] for b in os.urandom(22))
        check = hmac.new(data_key, f"boat-key-check:{wrap_id}".encode(), hashlib.sha256).hexdigest()[:32]
        base = url.split("/api/")[0]
        reg = original(
            "POST", base + "/api/boat/account/key/content-wraps" + (f"?org={org}" if org else ""),
            header_params={**dict(header_params or {}), "Content-Type": "application/json"},
            # recipient: the key this was sealed to; refused if the account's key changed meanwhile.
            # A dict: the generated REST client encodes JSON itself (a string here went out encoded twice).
            body={"wraps": [{"id": wrap_id, "wrapped": base64.b64encode(encrypt(data_key, [public])).decode(), "keyCheck": check, "recipient": str(public)}]},
        )
        reg.read()
        if not 200 <= reg.status < 300:
            raise PermissionError(f"could not register the sealing key (HTTP {reg.status}); nothing was sent")
        opened[wrap_id] = data_key

        def seal(text):
            nonce = os.urandom(12)
            sealed = AESGCM(data_key).encrypt(nonce, text.encode(), f"bk1.{wrap_id}".encode())
            return f"bk1.{wrap_id}." + base64.urlsafe_b64encode(nonce + sealed).decode().rstrip("=")

        for field in fields:
            value = parsed[field]
            if field == "envContents":
                parsed[field] = seal(value)
            elif field == "secretFiles":
                parsed[field] = seal(json.dumps(value))
            else:
                parsed[field] = {"$sealedJson": seal(json.dumps(value))}
        return parsed if isinstance(body, dict) else json.dumps(parsed)

    # SEALED KEY DELIVERY (owner_relay.deliver_sealed_keys): after a create, resume or fork, the
    # sandbox's new VM gets its data keys from HERE, in a background thread. The caller gets the
    # sandbox at once; `api_client.deliver_sealed_keys(sandbox_id)` waits for that delivery.
    deliveries = {}
    last_api = {}

    def sender(origin, headers):
        auth = {k: v for k, v in headers.items() if k.lower() in ("authorization", "x-boat-org")}

        def send(method, path, extra, body):
            answer = original(method, origin + path, header_params={**auth, **extra}, body=body)
            answer.read()
            return answer.status, answer.data
        return send

    def start_delivery(sandbox_id, api):
        future = Future()
        deliveries[sandbox_id] = future

        def run():
            try:
                future.set_result(deliver_keys(sender(*api), sandbox_id, private_key, data_key, root_signers))
            except BaseException as e:  # reported, and raised again by deliver_sealed_keys
                # A failed delivery is forgotten: the next deliver_sealed_keys tries again.
                if deliveries.get(sandbox_id) is future:
                    deliveries.pop(sandbox_id, None)
                logging.getLogger("boat_sdk").warning("sealed key delivery to %s failed: %s", sandbox_id, e)
                future.set_exception(e)
        # A daemon thread: a script that exits at once must call deliver_sealed_keys to wait for it.
        threading.Thread(target=run, name=f"boat-sealed-keys-{sandbox_id}", daemon=True).start()
        return future

    def deliver_sealed_keys(sandbox_id, timeout=None):
        """Wait for the data keys of `sandbox_id` to reach its VM (started after a create, resume
        or fork; started now otherwise). Returns how many keys went; raises if they did not."""
        future = deliveries.get(sandbox_id)
        if future is None:
            if "api" not in last_api:
                raise RuntimeError("no create, resume or fork went through this client yet: call boat_sdk.owner_relay.deliver_sealed_keys")
            future = start_delivery(sandbox_id, last_api["api"])
        return future.result(timeout=timeout)

    def after_box_write(method, url, header_params, response):
        if method != "POST" or not 200 <= response.status < 300 or not _BOX_WRITE.search(url.split("?")[0]):
            return
        response.read()
        try:
            answer = json.loads(response.data or b"{}")
        except ValueError:
            return
        if not isinstance(answer, dict):
            return
        sandbox = answer.get("sandbox")
        sandbox_id = (sandbox.get("id") if isinstance(sandbox, dict) else None) or answer.get("id")
        api = (url.split("/api/")[0], dict(header_params or {}))
        last_api["api"] = api
        if isinstance(sandbox_id, str):
            start_delivery(sandbox_id, api)

    def call_api(method, url, header_params=None, body=None, post_params=None, _request_timeout=None):
        body = seal_fields(method, url, header_params, body)
        # A call that reaches the sandbox's machine through boat (commands, processes, files,
        # prompts...) would show boat what your key protects. This SDK does not seal requests
        # to a sandbox yet: with your key on, such a call is refused here and never sent.
        path = url.split("?")[0]
        # A command log read asks for sealed chunks too: opened here (_fill_sealed_logs).
        if re.search(r"/command-history/[^/]+/logs$", path) and "include=" not in url:
            url = url + ("&" if "?" in url else "?") + "include=chunks"
        route_org = re.search(r"[?&]org=([^&]+)", url)
        if _MACHINE_ROUTE.search(path) and key_on(route_org.group(1) if route_org else None, header_params, url):
            raise PermissionError(
                "your customer key is on: this call would reach the sandbox through boat, so it was not sent. "
                "Run it with the boat CLI or the TypeScript SDK (ownerRoutingFetch), which seal it to the sandbox."
            )
        response = original(method, url, header_params=header_params, body=body, post_params=post_params, _request_timeout=_request_timeout)
        if "Boat-Key-Grant" in (header_params or {}):
            after_box_write(method, url, header_params, response)
            return response
        if response.status == 428:
            response.read()
            payload = json.loads(response.data or b"{}")
            if payload.get("code") == "key_required":
                response = again(method, url, header_params, body, post_params, _request_timeout, payload.get("wraps", []))
                after_box_write(method, url, header_params, response)
            return response
        after_box_write(method, url, header_params, response)
        if method == "GET" and 200 <= response.status < 300:
            response.read()
            # A read is opened HERE only, never sent again with the data keys: boat would
            # then open the values to build its answer, and read them.
            response = open_here(response)
        return response

    api_client.call_api = call_api
    api_client.deliver_sealed_keys = deliver_sealed_keys
    return api_client
