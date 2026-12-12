"""OS clipboard driver verbs.

Each verb resolves its platform's adapter from the "clipboard" registry. Both
platforms write through the W3C set-clipboard endpoint. Pasting is not symmetric:
Android has a PASTE key event and iOS has nothing equivalent, so the ios row has
no "paste" entry and that verb alone raises.

On an iOS real device the endpoint writes the pasteboard from WebDriverAgent's
process, and iOS applies a pasteboard write only from the foreground app. The ios
row therefore brings WebDriverAgent to the foreground for the write and returns
the previously foreground app afterwards (Appium XCUITest clipboard guide). A
simulator applies the write from any process, so the row writes directly there.
"""
import logging
import time

from testmu_appium._v4._helpers import _adapters
from testmu_appium._v4._helpers.app_lifecycle import _settle_activate
from testmu_appium._v4._helpers.foreground import foreground_app
from testmu_appium._v4._helpers.keyevent import keyevent
from testmu_appium._v4._vars import var

_log = logging.getLogger("testmu_appium")

#: Platforms whose driver serves the W3C set/get pasteboard endpoints.
_WRITES_CLIPBOARD = frozenset({"android", "ios"})

#: WebDriverAgent's runner bundle id.
_WDA_BUNDLE_ID = "com.facebook.WebDriverAgentRunner.xctrunner"
_SPRINGBOARD = "com.apple.springboard"
#: XCUITest's `waitForIdleTimeout` default, in seconds.
_XCUITEST_IDLE_TIMEOUT_S = 10
#: Bound and interval for WebDriverAgent reaching the foreground.
_WDA_FRONT_TIMEOUT_S = 5.0
_WDA_FRONT_POLL_S = 0.2

#: Session id -> whether the session drives an iOS simulator.
_simulator_by_session: dict[str, bool] = {}


def _android_set_text(driver, text: str) -> None:
    driver.set_clipboard_text(text)


def _android_paste(driver, description: str) -> None:
    keyevent(driver, "PASTE", description=description)


def _android_clear(driver) -> None:
    driver.set_clipboard_text("")


def _capability(driver, name: str) -> str:
    caps = getattr(driver, "capabilities", None) or {}
    return str(caps.get(name) or caps.get(f"appium:{name}") or "")


def _ios_is_simulator(driver) -> bool:
    """Whether the session drives a simulator, per WebDriverAgent's device info.

    A failed or inconclusive read counts as a real device: the foreground write
    also works on a simulator, while a direct write on a real device is dropped.
    """
    session = str(getattr(driver, "session_id", "") or "")
    if session in _simulator_by_session:
        return _simulator_by_session[session]
    try:
        info = driver.execute_script("mobile: deviceInfo", {}) or {}
        simulator = info.get("isSimulator") is True
    except Exception as e:  # noqa: BLE001 — falls back to the real-device path
        _log.debug("[clipboard] device info unavailable: %s", e)
        simulator = False
    if session:
        _simulator_by_session[session] = simulator
    return simulator


def _idle_timeout(driver) -> float | None:
    """The session's `waitForIdleTimeout` setting; None when unset or unreadable."""
    try:
        value = (driver.get_settings() or {}).get("waitForIdleTimeout")
    except Exception as e:  # noqa: BLE001 — the activation still works, only slower
        _log.debug("[clipboard] settings unavailable: %s", e)
        return None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _set_idle_timeout(driver, seconds: float) -> None:
    try:
        driver.update_settings({"waitForIdleTimeout": seconds})
    except Exception as e:  # noqa: BLE001 — the activation still works, only slower
        _log.debug("[clipboard] waitForIdleTimeout=%s not applied: %s", seconds, e)


def _ios_activate_wda(driver, wda: str) -> None:
    """Bring WebDriverAgent to the foreground.

    WebDriverAgent never reports idle while it serves requests, so activating it
    under the session's idle wait blocks for the whole `waitForIdleTimeout`. The
    wait is disabled for this one activation, and the foreground is polled instead.
    The previous value is restored afterwards; an unset value is restored to the
    XCUITest default.
    """
    previous = _idle_timeout(driver)
    _set_idle_timeout(driver, 0)
    try:
        driver.execute_script("mobile: activateApp", {"bundleId": wda})
        _wait_until_front(driver, wda)
    finally:
        _set_idle_timeout(driver, _XCUITEST_IDLE_TIMEOUT_S if previous is None else previous)


def _wait_until_front(driver, bundle_id: str) -> None:
    """Poll `mobile: activeAppInfo` until ``bundle_id`` is in the foreground.

    Reads the bundle id directly rather than through `foreground_app`, which
    records the foreground pid for WebView target ownership: WebDriverAgent's
    pid must not replace the app under test's there.
    """
    deadline = time.monotonic() + _WDA_FRONT_TIMEOUT_S
    while True:
        try:
            front = (driver.execute_script("mobile: activeAppInfo", {}) or {}).get("bundleId")
        except Exception as e:  # noqa: BLE001 — the write is attempted regardless
            _log.debug("[clipboard] active app unavailable: %s", e)
            return
        if front == bundle_id:
            return
        if time.monotonic() >= deadline:
            _log.warning("[clipboard] %s not in the foreground after %.1fs (front: %s)",
                         bundle_id, _WDA_FRONT_TIMEOUT_S, front or "unknown")
            return
        time.sleep(_WDA_FRONT_POLL_S)


def _ios_restore_foreground(driver, front: str) -> None:
    """Return ``front`` to the foreground after the write."""
    if front == _SPRINGBOARD:
        driver.execute_script("mobile: pressButton", {"name": "home"})
        foreground_app(driver)
        return
    driver.execute_script("mobile: activateApp", {"bundleId": front})
    _settle_activate(driver, front)


def _ios_write(driver, text: str) -> None:
    """Write the pasteboard with WebDriverAgent in the foreground on a real device.

    The foreground app is read before the switch and restored after the write,
    including when the activation or the write raises.
    """
    if _ios_is_simulator(driver):
        driver.set_clipboard_text(text)
        return
    wda = _WDA_BUNDLE_ID
    front = foreground_app(driver) or _capability(driver, "bundleId")
    if not front or front == wda:
        _log.warning("[clipboard] foreground app unknown; writing without a foreground switch")
        driver.set_clipboard_text(text)
        return
    try:
        _ios_activate_wda(driver, wda)
        driver.set_clipboard_text(text)
    finally:
        _ios_restore_foreground(driver, front)
    _log.debug("[clipboard] wrote via %s, restored %s", wda, front)


def _ios_set_text(driver, text: str) -> None:
    _ios_write(driver, text)


def _ios_clear(driver) -> None:
    _ios_write(driver, "")


#: There is deliberately no ios "paste": no paste key exists, and cmd+V only reaches
#: an app with a hardware keyboard attached. The iOS way is to long-press the field
#: and tap "Paste" — ordinary elements the agent already sees — so refusing sends
#: the caller down a path that works.
_adapters.register("clipboard", {
    "android": {
        "set_text": _android_set_text,
        "paste": _android_paste,
        "clear": _android_clear,
    },
    "ios": {
        "set_text": _ios_set_text,
        "clear": _ios_clear,
    },
})


def set_clipboard(driver, text, *, description: str = "") -> None:
    """Replace the plain-text clipboard with ``text``.

    Resolution happens here so a value produced by an earlier generated step is
    read at replay time rather than frozen into the exported test.
    """
    write = _adapters.adapter("clipboard", "set_text", "set_clipboard")
    write(driver, str(var(text)))
    suffix = f" — {description}" if description else ""
    _log.info("set_clipboard: wrote plain text%s", suffix)


def paste_clipboard(driver, *, description: str = "") -> None:
    """Paste at the focused editable control without reading clipboard content."""
    paste = _adapters.adapter("clipboard", "paste", "paste_clipboard")
    paste(driver, description)
    suffix = f" — {description}" if description else ""
    _log.info("paste_clipboard%s", suffix)


def clear_clipboard(driver, *, description: str = "") -> None:
    """Clear the plain-text clipboard."""
    clear = _adapters.adapter("clipboard", "clear", "clear_clipboard")
    clear(driver)
    suffix = f" — {description}" if description else ""
    _log.info("clear_clipboard%s", suffix)
