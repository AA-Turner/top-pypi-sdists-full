# @scry.entry
# id: code.apns-client~c94083c2
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:push-notifications", "push-notifications", "topic:apns", "apns", "topic:ios", "ios", "scope:lib", "lib"]
# summary: >
#   Sends one push notification to one iPhone through Apple's push
#   service (APNs), over HTTP/2 against api.push.apple.com. Signs a
#   token-based ES256 JWT from the secrets apns.auth_key (the .p8),
#   apns.key_id and apns.team_id, reuses it for 45 minutes (Apple wants
#   a new one at least every 60 and refuses new ones more often than
#   every 20), and returns a SendResult that says whether the device
#   token is dead (410 Unregistered, 400 BadDeviceToken, 400
#   DeviceTokenNotForTopic) so the caller drops it. Secret values are
#   read in-process and never logged or returned. Also: APNs, Apple push
#   notification service, apns-topic, ai.reflecttech.app, JWT bearer
#   provider token, apns.auth_key, 410 Unregistered, BadDeviceToken,
#   h2, httpx http2, send_push.
# rationale: >
#   The box needs one small place that knows how to talk to Apple's push
#   service, so the event hooks, the Settings switch and the tests never
#   handle the signing key or the HTTP details.
# applies: >
#   sending an iOS push notification, debugging an APNs refusal,
#   rotating the APNs key, changing the app's bundle ID
# seeded_questions:
#   - "How does the box send an iOS push notification?"
#   - "Which APNs endpoint and topic does reflect use?"
#   - "How long is the APNs JWT reused?"
#   - "apns BadDeviceToken drop token"
# @scry.entry.end
"""APNs client: token-based (JWT) pushes over HTTP/2, production endpoint."""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

APNS_HOST = "https://api.push.apple.com"
BUNDLE_ID = "ai.reflecttech.app"
# The alarm's own sound, bundled in the app (prmichaelsen/reflect-mobile). A
# build without the file plays the default sound.
ALARM_SOUND = "alarm.wav"
JWT_TTL_S = 45 * 60  # Apple: refresh at most every 20 min, at least every 60
DEAD_REASONS = {"Unregistered", "BadDeviceToken", "DeviceTokenNotForTopic"}
TIMEOUT_S = 10.0

_lock = threading.Lock()
_jwt_cache: dict = {"token": None, "at": 0.0}


@dataclass(frozen=True)
class Credentials:
    key_pem: str
    key_id: str
    team_id: str


@dataclass(frozen=True)
class SendResult:
    ok: bool
    status: int
    reason: str = ""

    @property
    def dead_token(self) -> bool:
        """Apple says this device token will never work again."""
        return self.status == 410 or self.reason in DEAD_REASONS


def load_credentials(directory: Optional[Path] = None) -> Credentials:
    """Read the three APNs secrets. Raises FileNotFoundError naming the
    missing secret (never its value)."""
    if directory is None:
        from agent.lib.secret_redact import secrets_dir  # noqa: PLC0415
        directory = secrets_dir()
    out = []
    for name in ("apns.auth_key", "apns.key_id", "apns.team_id"):
        path = directory / name
        if not path.is_file():
            raise FileNotFoundError(f"missing secret {name}")
        out.append(path.read_text().strip())
    return Credentials(key_pem=out[0], key_id=out[1], team_id=out[2])


def make_jwt(creds: Credentials, now: Optional[float] = None) -> str:
    """The provider token: ES256, header kid = key ID, claims iss = team ID, iat."""
    import jwt  # noqa: PLC0415
    iat = int(now if now is not None else time.time())
    return jwt.encode({"iss": creds.team_id, "iat": iat}, creds.key_pem,
                      algorithm="ES256", headers={"kid": creds.key_id})


def bearer(creds: Credentials, now: Optional[float] = None) -> str:
    """A cached provider token, signed anew after JWT_TTL_S."""
    t = now if now is not None else time.time()
    with _lock:
        if _jwt_cache["token"] is None or t - _jwt_cache["at"] >= JWT_TTL_S \
                or _jwt_cache.get("kid") != creds.key_id:
            _jwt_cache.update(token=make_jwt(creds, t), at=t, kid=creds.key_id)
        return _jwt_cache["token"]


def build_payload(title: str, body: str, url: str, *, kind: str = "") -> dict:
    """The aps alert plus the keys the app reads on a tap: url, kind. An
    alarm is time-sensitive (it shows through a Focus) and has its own sound."""
    aps: dict = {"alert": {"title": title, "body": body}, "sound": "default"}
    if kind == "alarm":
        aps.update({"sound": ALARM_SOUND, "interruption-level": "time-sensitive",
                    "relevance-score": 1.0})
    return {"aps": aps, "url": url, "kind": kind}


def send_push(token: str, payload: dict, *, collapse_id: str = "",
              creds: Optional[Credentials] = None,
              post: Optional[Callable] = None) -> SendResult:
    """Send one alert. ``post(url, headers, body) -> (status, body_text)``
    is injectable for tests; the default uses httpx over HTTP/2."""
    try:
        creds = creds or load_credentials()
        auth = bearer(creds)
    except Exception as exc:  # noqa: BLE001
        return SendResult(False, 0, f"credentials: {type(exc).__name__}")
    headers = {
        "authorization": f"bearer {auth}",
        "apns-topic": BUNDLE_ID,
        "apns-push-type": "alert",
        "apns-priority": "10",
        "content-type": "application/json",
    }
    if collapse_id:
        headers["apns-collapse-id"] = collapse_id[:64]
    url = f"{APNS_HOST}/3/device/{token}"
    body = json.dumps(payload)
    try:
        status, text = (post or _httpx_post)(url, headers, body)
    except Exception as exc:  # noqa: BLE001
        return SendResult(False, 0, f"transport: {type(exc).__name__}")
    if status == 200:
        return SendResult(True, 200)
    try:
        reason = str(json.loads(text).get("reason", ""))
    except (ValueError, AttributeError):
        reason = ""
    return SendResult(False, status, reason)


def _httpx_post(url: str, headers: dict, body: str) -> tuple[int, str]:
    import httpx  # noqa: PLC0415
    with httpx.Client(http2=True, timeout=TIMEOUT_S) as client:
        r = client.post(url, headers=headers, content=body)
        return r.status_code, r.text
