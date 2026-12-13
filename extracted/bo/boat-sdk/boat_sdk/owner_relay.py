
"""A sandbox owned by the customer's key: the sealed owner relay (docs: security/customer-held-keys).

The same protocol as the TypeScript SDK (owner/ownerAuth.ts, ownerRelayClient.ts), the CLI
(owner_relay.rs) and the dashboard (ownerRelay.ts). It trusts NOTHING the backend says about the VM:

    GET owner-identity -> fleet           signed by the boat root key pinned here
                          statement (v2)  signed by that node's key in the fleet
                          owner chain     statement owner -rotation-> ... -> YOUR key
                       => the VM identity (seal to it, check its reply signature)
    POST owner-relay/<route>  Boat-Auth (session cert <= 5 min, signed by your key), body sealed
                       => reply signed by the VM identity, sealed to a key made for this request

Only `cryptography` (the SDK already depends on it) and the standard library.
"""
import base64
import hashlib
import json
import os
import re
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

# The boat root keys the fleet is signed by (bare-metal-node/trust/release-signers.prod).
BOAT_ROOT_SIGNERS = "# Production release trust root (OpenSSH allowed_signers format).\n# The private half of every key stays with its owner. Never in this repository or CI.\n#\n# Release signers. A line with namespaces=\"boat-release\" may sign releases only.\n# Only boat-root signs the fleet list and the harness policy.\n# Add or remove a signer: change one line in a PR. A node uses the new list after\n# it installs a release that a signer of its CURRENT list signed.\nboat-root namespaces=\"boat-release,boat-fleet,boat-harness-policy\" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN1aTO3q2LShGZK4GVJzEJPXdHdqMqnRAxQc6e0w9C/V boat-root-2026\nkirill-release namespaces=\"boat-release\" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMp3Z+iaCWGUQj4fXr9ZWn+ii2mCjiZOjABJmekLNq4n kirill-release-2026\nantoine-release namespaces=\"boat-release\" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJU+ws0SRkLSMi5k5FK6Ob9A7zGnk8l9aXPHjr68iOOn antoine-release-2026\njacob-release namespaces=\"boat-release\" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGxf8FgPzrQoCMZvJtzjMBHRYRJuKXWLkKTJBphnWWSk jacob-release-2026\nkirill-mac-release namespaces=\"boat-release\" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIE9LsWs0dEDExTTdcgXSR7hUpPF7/yQp4dvP96YYJWIM kirill-mac-release-2026\n"

CUSTOMER_KEYS_ROUTE = "/customer-keys"
CLIENT_SESSION_SECONDS = 300


class OwnerAuthError(Exception):
    """A check that does not hold. `reason` names it (same codes as ownerAuth.ts)."""

    def __init__(self, reason, message=None):
        super().__init__(message or reason)
        self.reason = reason


class OwnerVmError(Exception):
    """The VM itself answered an error (signed and sealed: the relay did not make it up)."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def _b64u(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64u(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _two_fields(line):
    return " ".join((line or "").strip().split()[:2])


def canonical(value):
    """ownerAuth.canonical: sorted keys, no spaces (JSON.stringify for every leaf)."""
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical(value[k]) for k in sorted(value)) + "}"
    if isinstance(value, list):
        return "[" + ",".join(canonical(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


# -- the customer's ONE key --------------------------------------------------------
# age secret (32 bytes) --X25519--> encPub; --HKDF-SHA256(info boat-owner-sign/v1)--> ed25519 seed --> signPub

_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _bech32_polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            if (top >> i) & 1:
                chk ^= gen[i]
    return chk


def _bech32_decode(text, hrp):
    lower = text.strip().lower()
    sep = lower.rfind("1")
    if lower[:sep] != hrp:
        raise OwnerAuthError("bad_key", f"not a {hrp} key")
    data = [_BECH32.find(c) for c in lower[sep + 1:]]
    if len(data) < 6 or any(d < 0 for d in data):
        raise OwnerAuthError("bad_key", "bad bech32 characters")
    expanded = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    if _bech32_polymod(expanded + data) != 1:
        raise OwnerAuthError("bad_key", "bad bech32 checksum")
    acc = bits = 0
    out = bytearray()
    for d in data[:-6]:
        acc = (acc << 5) | d
        bits += 5
        if bits >= 8:
            bits -= 8
            out.append((acc >> bits) & 0xFF)
    if bits >= 5 or acc & ((1 << bits) - 1):
        raise OwnerAuthError("bad_key", "bad bech32 padding")
    return bytes(out)


def _ssh_string(raw):
    return len(raw).to_bytes(4, "big") + raw


def _ssh_line(public_key, comment):
    raw = public_key.public_bytes_raw()
    return "ssh-ed25519 " + base64.b64encode(_ssh_string(b"ssh-ed25519") + _ssh_string(raw)).decode() + " " + comment


class CustomerOwner:
    """The owner keys of a customer-held key (`AGE-SECRET-KEY-1...`). Same bytes as the CLI and ownerAuth.ts."""

    def __init__(self, private_key):
        line = next((l.strip() for l in private_key.splitlines() if l.strip().startswith("AGE-SECRET-KEY-1")), None)
        if not line:
            raise ValueError("not an age private key (AGE-SECRET-KEY-1...)")
        secret = _bech32_decode(line, "age-secret-key-")
        if len(secret) != 32:
            raise OwnerAuthError("bad_key", "an age identity is 32 bytes")
        seed = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"", info=b"boat-owner-sign/v1").derive(secret)
        self.sign = Ed25519PrivateKey.from_private_bytes(seed)
        self.sign_pub = _ssh_line(self.sign.public_key(), "boat-customer-owner")
        self.enc_pub = _b64u(X25519PrivateKey.from_private_bytes(secret).public_key().public_bytes_raw())


# -- SSHSIG (PROTOCOL.sshsig, ed25519, sha512) -----------------------------------------

def ssh_sign(key, message, namespace):
    """`ssh-keygen -Y sign -n <namespace>` over `message`, in process."""
    if isinstance(message, str):
        message = message.encode()
    blob = _ssh_string(b"ssh-ed25519") + _ssh_string(key.public_key().public_bytes_raw())
    ns = namespace.encode()
    signed = b"SSHSIG" + _ssh_string(ns) + _ssh_string(b"") + _ssh_string(b"sha512") + _ssh_string(hashlib.sha512(message).digest())
    sig = key.sign(signed)
    body = b"SSHSIG" + (1).to_bytes(4, "big") + _ssh_string(blob) + _ssh_string(ns) + _ssh_string(b"") + _ssh_string(b"sha512") \
        + _ssh_string(_ssh_string(b"ssh-ed25519") + _ssh_string(sig))
    text = base64.b64encode(body).decode()
    return "-----BEGIN SSH SIGNATURE-----\n" + "\n".join(text[i:i + 70] for i in range(0, len(text), 70)) + "\n-----END SSH SIGNATURE-----\n"


class _Reader:
    def __init__(self, buf):
        self.buf, self.at = buf, 0

    def take(self, n):
        if self.at + n > len(self.buf):
            raise OwnerAuthError("bad_signature", "signature is truncated")
        out = self.buf[self.at:self.at + n]
        self.at += n
        return out

    def string(self):
        return self.take(int.from_bytes(self.take(4), "big"))

    def done(self):
        return self.at == len(self.buf)


def _raw_ed25519(line):
    parts = (line or "").strip().split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519":
        raise OwnerAuthError("bad_key", "not an ssh-ed25519 key")
    r = _Reader(base64.b64decode(parts[1]))
    if r.string() != b"ssh-ed25519":
        raise OwnerAuthError("bad_key", "not an ssh-ed25519 key")
    key = r.string()
    if len(key) != 32 or not r.done():
        raise OwnerAuthError("bad_key", "an ed25519 key is 32 bytes")
    return key


def ssh_verify(public_line, message, signature, namespace):
    """Verify an SSHSIG by exactly `public_line` for `namespace`. Raises OwnerAuthError."""
    if isinstance(message, str):
        message = message.encode()
    m = re.search(r"-----BEGIN SSH SIGNATURE-----([\s\S]+?)-----END SSH SIGNATURE-----", signature or "")
    if not m:
        raise OwnerAuthError("bad_signature", "not an armored SSH signature")
    r = _Reader(base64.b64decode(re.sub(r"\s+", "", m.group(1))))
    if r.take(6) != b"SSHSIG" or int.from_bytes(r.take(4), "big") != 1:
        raise OwnerAuthError("bad_signature", "not an SSHSIG v1")
    want = _raw_ed25519(public_line)
    pk = _Reader(r.string())
    if pk.string() != b"ssh-ed25519" or pk.string() != want or not pk.done():
        raise OwnerAuthError("bad_signature", "signed by another key")
    if r.string() != namespace.encode():
        raise OwnerAuthError("bad_signature", "signature for another namespace")
    reserved = r.string()
    hash_alg = r.string()
    if hash_alg not in (b"sha512", b"sha256"):
        raise OwnerAuthError("bad_signature", "unknown signature hash")
    sr = _Reader(r.string())
    if not r.done() or sr.string() != b"ssh-ed25519":
        raise OwnerAuthError("bad_signature", "not an ed25519 signature")
    sig = sr.string()
    if len(sig) != 64 or not sr.done():
        raise OwnerAuthError("bad_signature", "a malformed ed25519 signature")
    digest = hashlib.new(hash_alg.decode(), message).digest()
    signed = b"SSHSIG" + _ssh_string(namespace.encode()) + _ssh_string(reserved) + _ssh_string(hash_alg) + _ssh_string(digest)
    try:
        Ed25519PublicKey.from_public_bytes(want).verify(sig, signed)
    except InvalidSignature:
        raise OwnerAuthError("bad_signature", "bad signature") from None


def _allowed_signer(signers, principal, namespace):
    """The key of `principal` for `namespace` in an allowed_signers text (releaseTrust.ts rules)."""
    for raw in signers.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r'^(\S+)\s+(?:(\S+)\s+)?(ssh-ed25519\s+[A-Za-z0-9+/]+={0,2})(?:\s.*)?$', line)
        if not m or principal not in m.group(1).split(","):
            continue
        if m.group(2) is not None:
            opt = re.match(r'^namespaces="([^"]*)"$', m.group(2))
            if not opt or namespace not in opt.group(1).split(","):
                continue
        return m.group(3)
    return None


# -- seal (ECIES: X25519 + HKDF-SHA256 + AES-256-GCM) -------------------------------------

def _seal_key(shared, salt, context):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"boat-seal/v1\0" + context.encode()).derive(shared)


def seal(recipient_b64u, plaintext, context):
    """Seal `plaintext` to a raw X25519 public key, bound to `context` (AAD)."""
    recipient = _unb64u(recipient_b64u)
    eph = X25519PrivateKey.generate()
    eph_pub = eph.public_key().public_bytes_raw()
    shared = eph.exchange(X25519PublicKey.from_public_bytes(recipient))
    iv = os.urandom(12)
    ct = AESGCM(_seal_key(shared, eph_pub + recipient, context)).encrypt(iv, plaintext, context.encode())
    return f"s1.{_b64u(eph_pub)}.{_b64u(iv)}.{_b64u(ct)}"


def _open(reply_key, sealed, context):
    parts = sealed.split(".")
    if len(parts) != 4 or parts[0] != "s1":
        raise OwnerAuthError("bad_seal", "not a sealed value")
    try:
        eph = _unb64u(parts[1])
        shared = reply_key.exchange(X25519PublicKey.from_public_bytes(eph))
        key = _seal_key(shared, eph + reply_key.public_key().public_bytes_raw(), context)
        return AESGCM(key).decrypt(_unb64u(parts[2]), _unb64u(parts[3]), context.encode())
    except Exception:
        raise OwnerAuthError("bad_seal", "the sealed reply does not open with this request's key") from None


# -- the VM, verified ---------------------------------------------------------------

def verify_owner_identity(body, root_signers, me):
    """Check, with only the pinned root signers and your own key, that the VM behind the sandbox
    is a VM a fleet node built, with this identity, owned by `me` now. Returns
    {"vm", "identity": {"signPub", "encPub"}}. Raises OwnerAuthError naming the first thing that does not hold."""
    if not isinstance(body, dict) or not body.get("fleet") or not body.get("statement") or not body.get("statementSignature") or not body.get("nodeId") or not body.get("vm"):
        raise OwnerAuthError("no_identity", "the backend sent no signed statement for this sandbox")
    vm, node_id = body["vm"], body["nodeId"]
    root = _allowed_signer(root_signers, "boat-root", "boat-fleet")
    if not root:
        raise OwnerAuthError("bad_fleet", "no boat root key for the fleet")
    try:
        ssh_verify(root, body["fleet"]["text"], body["fleet"]["signature"], "boat-fleet")
    except OwnerAuthError as e:
        raise OwnerAuthError("bad_fleet", f"the fleet is not signed by the boat root key: {e}") from None
    fleet = json.loads(body["fleet"]["text"])
    if fleet.get("schema") != "boat-fleet/1":
        raise OwnerAuthError("bad_fleet", "not a boat-fleet/1")
    node = next((n for n in fleet.get("nodes") or [] if n.get("nodeId") == node_id), None)
    if not node:
        raise OwnerAuthError("node_not_in_fleet", f"node {node_id} is not in the signed fleet")
    try:
        ssh_verify(_two_fields(node.get("identityKey")), body["statement"], body["statementSignature"], "boat-vm-statement")
    except OwnerAuthError as e:
        raise OwnerAuthError("bad_statement", f"the VM statement is not signed by node {node_id}: {e}") from None
    statement = json.loads(body["statement"])
    if statement.get("schema") != "boat-vm-statement/2" or not statement.get("owner") or not statement.get("identity"):
        raise OwnerAuthError("bad_statement", "not a v2 statement with an owner and an identity")
    if statement.get("vmName") != vm or statement.get("nodeId") != node_id:
        raise OwnerAuthError("wrong_vm", f"the statement is about {statement.get('vmName')} on {statement.get('nodeId')}, not {vm}")
    owner = statement["owner"]
    for link in body.get("ownerChain") or []:
        r = link.get("rotation") or {}
        if r.get("v") != 1 or r.get("vm") != vm:
            raise OwnerAuthError("wrong_vm", "an owner rotation for another VM")
        if _two_fields(r.get("from")) != _two_fields(owner.get("signPub")):
            raise OwnerAuthError("not_current_owner", "an owner rotation is not signed by the owner before it")
        to = r.get("to") or {}
        if to.get("kind") not in ("customer", "boat-default") or not re.match(r"^ssh-ed25519 [A-Za-z0-9+/]+={0,2}", to.get("signPub") or "") \
                or not re.fullmatch(r"[A-Za-z0-9_-]{43}", to.get("encPub") or ""):
            raise OwnerAuthError("bad_owner", "a rotation to a bad owner")
        ssh_verify(owner["signPub"], canonical(r), link.get("sig"), "boat-owner-rotate")
        owner = to
    if owner.get("kind") != "customer" or _two_fields(owner.get("signPub")) != _two_fields(me.sign_pub) or owner.get("encPub") != me.enc_pub:
        raise OwnerAuthError("wrong_owner", f"{vm} is owned by {_two_fields(owner.get('signPub'))}, not by your key")
    # Only an identity the VM made AFTER boat's reach was revoked, for this owner (identityRefresh).
    fresh = statement.get("identityRefresh") or {}
    if fresh.get("afterRevoke") is not True or not isinstance(fresh.get("owner"), str) or _two_fields(fresh["owner"]) != _two_fields(owner["signPub"]):
        raise OwnerAuthError("identity_not_refreshed", f"{vm} is moving to your key: its node has not yet attested an identity made after boat's access was removed. Nothing was sent.")
    return {"vm": vm, "identity": {"signPub": _two_fields(statement["identity"]["signPub"]), "encPub": statement["identity"]["encPub"]}}


class OwnedSandbox:
    """One sandbox, verified once, then any number of sealed requests.

    `send(method, path, headers, body) -> (status, bytes)` is the HTTP transport; `path` starts
    at the API origin (`/api/boat/sandboxes/...`); `body` is a JSON object (the transport encodes it) or None."""

    def __init__(self, send, sandbox_id, private_key, root_signers=None):
        self._send = send
        self._base = "/api/boat/sandboxes/" + sandbox_id
        self.me = CustomerOwner(private_key)
        status, raw = send("GET", self._base + "/owner-identity", {}, None)
        body = _json(raw)
        if not 200 <= status < 300:
            raise OwnerAuthError("no_identity", f"owner-identity answered {status}: {(body or {}).get('message') or (body or {}).get('error') or ''}")
        self.verified = verify_owner_identity(body, root_signers or BOAT_ROOT_SIGNERS, self.me)

    def call(self, route, payload):
        """One request, one reply. Only a reply the VM identity signed is data; anything else raises."""
        vm, identity = self.verified["vm"], self.verified["identity"]
        session = Ed25519PrivateKey.generate()
        not_before = int(time.time()) - 30
        cert = {"v": 1, "vm": vm, "sessionPub": _ssh_line(session.public_key(), "boat-session"), "notBefore": not_before,
                "notAfter": not_before + CLIENT_SESSION_SECONDS, "scopes": [route], "certNonce": os.urandom(16).hex()}
        nonce = os.urandom(16).hex()
        sealed = seal(identity["encPub"], json.dumps(payload).encode(), f"{vm}\n{route}\n{nonce}")
        reply_key = X25519PrivateKey.generate()
        header = {"cert": {"cert": cert, "certSig": ssh_sign(self.me.sign, canonical(cert), "boat-owner-cert")}, "vm": vm, "route": route,
                  "issuedAt": int(time.time() * 1000), "nonce": nonce, "bodySha256": hashlib.sha256(sealed.encode()).hexdigest(),
                  "replyPub": _b64u(reply_key.public_key().public_bytes_raw())}
        header_text = canonical(header)
        auth = f"v1.{_b64u(header_text.encode())}.{_b64u(ssh_sign(session, header_text, 'boat-owner-req').encode())}"
        status, raw = self._send("POST", f"{self._base}/owner-relay{route}", {"Content-Type": "application/json", "Boat-Auth": auth}, {"sealed": sealed})
        outer = _json(raw) or {}
        packed = outer.get("encrypted") if isinstance(outer, dict) else None
        if not isinstance(packed, str):
            reason = outer.get("reason") or outer.get("message") or outer.get("error") or "no reply signed by the VM"
            raise OwnerAuthError("refused" if not 200 <= status < 300 else "unsealed_reply", f"{route}: HTTP {status} {reason}")
        m = re.match(r"^r1\.([A-Za-z0-9_-]+)\.(s1\..+)$", packed)
        if not m:
            raise OwnerAuthError("unsealed_reply", "a reply not signed by the sandbox")
        ssh_verify(identity["signPub"], f"{nonce}\n{m.group(2)}", _unb64u(m.group(1)).decode(), "boat-vm-reply")
        opened = json.loads(_open(reply_key, m.group(2), f"{vm}\n{nonce}"))
        if not 200 <= status < 300:
            err = opened if isinstance(opened, dict) else {}
            raise OwnerVmError(status, err.get("error") or f"HTTP {status}", f"{route}: {err.get('message') or err.get('error') or f'HTTP {status}'}")
        return opened


def _json(raw):
    try:
        return json.loads(raw or b"null")
    except ValueError:
        return None


# The VM is still moving under the key: ask again (any other failure is a refusal).
_NOT_YET_OWNED = {"no_identity", "wrong_owner", "identity_not_refreshed"}


def deliver_sealed_keys(send, sandbox_id, private_key, unwrap, root_signers=None, wait_seconds=600):
    """SEALED KEY DELIVERY after a create, resume or fork (the CLI's deliver_sealed_keys, the
    dashboard's deliverSealedKeys). The sandbox's new VM moves under your key, then waits for
    the data keys of its restore, env, secret files and setup script:

        GET key-request -> {ready, wraps}      (ready: the VM is owned by your key)
        GET owner-identity -> verified HERE     (boat root -> fleet -> statement -> owner chain -> your key)
        unwrap HERE -> POST owner-relay/customer-keys, sealed to the verified VM

    boat relays ciphertext only. `unwrap(wrap) -> 32 bytes` opens one wrap with your key.
    Returns how many keys went; 0 when the sandbox needs none."""
    deadline = time.monotonic() + wait_seconds
    not_yet = ""
    while True:
        status, raw = send("GET", f"/api/box/boxes/{sandbox_id}/key-request", {}, None)
        if not 200 <= status < 300:
            raise OwnerAuthError("key_request", f"key request: HTTP {status}")
        body = _json(raw) or {}
        wraps = body.get("wraps") or []
        if not wraps:
            return 0
        if body.get("ready") is True:
            owned = None
            try:
                owned = OwnedSandbox(send, sandbox_id, private_key, root_signers)
            except OwnerAuthError as e:
                if e.reason not in _NOT_YET_OWNED:
                    raise
                not_yet = str(e)
            if owned:
                keys = {w["id"]: base64.b64encode(unwrap(w)).decode() for w in wraps}
                answer = owned.call(CUSTOMER_KEYS_ROUTE, {"keys": keys})
                if not isinstance(answer, dict) or answer.get("success") is not True:
                    raise OwnerAuthError("keys_refused", f"the sandbox did not take your keys: {(answer or {}).get('error') or 'no reason'}")
                return len(keys)
        if time.monotonic() >= deadline:
            raise OwnerAuthError("not_yet_owned", f"sandbox {sandbox_id} did not move under your key in time"
                                 + (f" ({not_yet})" if not_yet else "") + "; its restore waits for your keys: call deliver_sealed_keys again to send them.")
        time.sleep(2)
