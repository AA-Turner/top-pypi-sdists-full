"""Playwright async-specific wiring.

Heal flow on Locator action timeout (inside testmu.step):
  Autoheal API → fresh selector → retry the same method on a fresh
  page.locator. Capped retry timeout (5s) so a bad heal fails fast.
  Writes the remap into the per-step cache so subsequent actions on
  the same stale locator skip the API entirely.

  On a hit, the retried call's return value goes back to the caller
  (``evaluate`` and other value-returning methods keep their result).

  On miss (autoheal returned None or the retry on the fresh locator
  also failed), we write a None sentinel into the cache and return
  ``_NOT_HANDLED``. The wrapper then re-raises the original Playwright
  TimeoutError so the user sees PW's real call-log diagnostic.
"""
import logging

from testmu import _config
from testmu._heal_cache import get_cache
from testmu._v4._heal_patch import install, _in_heal, _NOT_HANDLED

_log = logging.getLogger("testmu")

HEAL_METHODS = [
    "click", "dblclick", "fill", "type", "press_sequentially", "press",
    "hover", "check", "uncheck", "select_option",
    "set_input_files", "scroll_into_view_if_needed",
    "focus", "tap", "drag_to",
    # Not a verb, but it auto-waits for the element and times out the same
    # way when the element is gone. Generated scroll-into-view code calls it:
    # locator.evaluate("el => el.scrollIntoView({block: 'center'})").
    "evaluate",
    # execute_js(element=) finds a JS step's element with it before the
    # script's clock starts: locator.evaluate_handle("el => el").
    "evaluate_handle",
]

# Maps Playwright Locator method → autoheal API action_type enum
# (click | select | type | scroll). Methods omitted skip heal entirely;
# today that's `focus` and `drag_to` since the API has no slot for them.
_METHOD_TO_ACTION_TYPE = {
    "click": "click", "dblclick": "click", "tap": "click",
    "hover": "click", "check": "click", "uncheck": "click",
    "fill": "type", "type": "type", "press_sequentially": "type", "press": "type", "set_input_files": "type",
    "select_option": "select",
    "scroll_into_view_if_needed": "scroll",
    # The heal API has no neutral value; "click" is the generic
    # "find this element" hint. The retry still runs evaluate.
    "evaluate": "click",
    "evaluate_handle": "click",
}

_RETRY_TIMEOUT_CAP_MS = 5_000
_DEFAULT_TIMEOUT_MS = 30_000

# Warn once (not per-action) when auto_heal_version is configured to a
# non-empty value that isn't the recognized "AH2" — most likely a typo that
# would otherwise silently fall back to the legacy heal with no signal.
_ah_version_warned = False


def _capped_retry_kwargs(kwargs):
    """Cap explicit timeout so a misidentified fresh selector fails fast."""
    orig = kwargs.get("timeout")
    capped = min(orig if orig is not None else _DEFAULT_TIMEOUT_MS, _RETRY_TIMEOUT_CAP_MS)
    return {**kwargs, "timeout": capped}


def _capped_typing_kwargs(text, kwargs):
    """Cap only the wait: press_sequentially's timeout also covers the typing itself."""
    budget = len(str(text)) * kwargs.get("delay", 0)
    orig = kwargs.get("timeout")
    wait = (orig - budget) if orig is not None else _DEFAULT_TIMEOUT_MS
    return {**kwargs, "timeout": min(wait, _RETRY_TIMEOUT_CAP_MS) + budget}


async def _default_heal(page, description, method_name, original_locator, *args, **kwargs):
    """Re-locate the element and replay ``method_name`` on the fresh locator.

    Returns the replayed call's return value, or ``_NOT_HANDLED`` when the
    heal could not help (the wrapper then raises the original error).
    """
    if not _config.smart:
        return _NOT_HANDLED

    # Variable-target re-probe signal from the heal-patch reprobe branch: the
    # recorded locator holds a PRIOR run's value, so its name is stale. Popped so
    # it never leaks into the underlying verb args.
    _reprobe = bool(kwargs.pop("_reprobe", False))

    cache = get_cache()
    action_type = _METHOD_TO_ACTION_TYPE.get(method_name)
    if action_type is None:
        # method has no autoheal mapping (focus, drag_to) — nothing to try.
        return _NOT_HANDLED

    # AH2 gate is a GLOBAL binding config (mirror kane_version), not per-step:
    # set once via configure(auto_heal_version="AH2"), read here via _configure.get.
    from testmu import _configure
    from testmu._step import mark_autoheal
    global _ah_version_warned
    ah_version = _configure.get("auto_heal_version", "")
    use_ax = ah_version == "AH2"
    if ah_version and not use_ax and not _ah_version_warned:
        _log.warning("[heal] unrecognized auto_heal_version=%r — using legacy heal", ah_version)
        _ah_version_warned = True
    try:
        if use_ax:
            from testmu._v4._helpers.autoheal_ax import run_locator_heal
            # NOTE: `_selector` is a private Playwright internal attribute — no
            # public API exposes the locator's original selector string. If a
            # Playwright upgrade renames/removes it, this degrades to "" (the
            # heal still runs, it just loses the re-anchor hint for the AH2
            # endpoint). test_ah2_extracts_previous_selector_from_real_locator
            # (test_heal_gate.py) asserts non-empty extraction against a REAL
            # page.locator(...), so a rename fails CI loudly instead of
            # silently dropping the hint.
            previous = getattr(getattr(original_locator, "_impl_obj", None), "_selector", "") or ""
            healed = await run_locator_heal(page, description, action_type, previous_selectors=previous, reprobe=_reprobe)
        else:
            from testmu._v4._helpers.autoheal import autoheal_locator
            healed = await autoheal_locator(page, description, action_type)
    except Exception as e:  # noqa: BLE001
        _log.warning("[heal] heal call raised (treating as miss): %s", e)
        healed = None

    if healed:
        selector = healed["locator"]
        if healed.get("locator_type") == "xpath":
            selector = f"xpath={selector}"

        # Frame-scoped heal: rebuild the frame chain (root→leaf) so an element
        # inside an iframe is retried in its own frame, not at the top level
        # (where a frame-relative selector cannot resolve).
        frame_chain = healed.get("frame_chain") or []
        root = page
        for fr in frame_chain:
            fsel = fr["locator"]
            if fr.get("locator_type") == "xpath":
                fsel = f"xpath={fsel}"
            root = root.frame_locator(fsel)

        # _in_heal makes the wrapped retry run the RAW method — no re-heal on
        # the fresh locator — so heal is exactly one attempt per failure.
        token = _in_heal.set(True)
        try:
            fresh = root.locator(selector)
            option_index = healed.get("option_index") if method_name == "select_option" else None
            if option_index is not None:
                # A re-probed select whose option a variable chooses: heal
                # returned the OPTION for the current value — select it on its
                # <select>, not the recorded (prior run's) value.
                fresh = fresh.locator("xpath=ancestor-or-self::select[1]")
                retry_kwargs = {k: v for k, v in _capped_retry_kwargs(kwargs).items()
                                if k not in ("value", "label", "index", "element")}
                result = await fresh.select_option(index=option_index, **retry_kwargs)
            else:
                retry_kwargs = _capped_retry_kwargs(kwargs)
                if method_name == "press_sequentially":
                    # testmu.fill cleared the stale locator, not this one, and an
                    # earlier attempt may have typed part of the text here.
                    await fresh.fill("", timeout=retry_kwargs["timeout"])
                    retry_kwargs = _capped_typing_kwargs(args[0], kwargs)
                result = await getattr(fresh, method_name)(*args, **retry_kwargs)
        except Exception as e:
            _log.warning(
                "[heal] retry on fresh locator %r failed: %s",
                selector, e,
            )
            # fall through to negative-cache write below
        else:
            # The per-step positive cache replays via page.locator(<selector>) —
            # top-level only, so it cannot carry frame scope. Cache main-frame
            # heals; re-heal a framed element each action (correctness > speed).
            if cache is not None and not frame_chain and option_index is None:
                try:
                    cache[original_locator] = selector
                except TypeError:
                    pass
            _log.info(
                "[heal] %s '%s' → fresh locator %s",
                method_name, description, selector[:80],
            )
            # A reprobe re-locates on every run by design, so it is not a heal to report.
            if not _reprobe:
                mark_autoheal()
            return result
        finally:
            _in_heal.reset(token)

    # Heal missed — write negative sentinel so subsequent actions on the
    # same locator skip the API and surface PW's real diagnostic.
    if cache is not None:
        try:
            cache[original_locator] = None
        except TypeError:
            pass

    return _NOT_HANDLED


def _install_long_press(Locator):
    """Expose ``long_press`` as a METHOD on the native Playwright Locator.

    The code generator emits a selector-bound long press as
    ``await _loc_N.long_press(duration=...)`` — a method call on the materialised
    DOM-selector Locator, mirroring the selectorless ``VisionLocator.long_press``
    method. The native Playwright Locator has no such method, so attach one that
    delegates to the selector-bound ``testmu.long_press`` entry (validate → hover →
    mouse.down → hold → mouse.up; a templated ``variables=`` map passes through).
    Idempotent: a re-import won't re-wrap.
    """
    if getattr(Locator, "long_press", None) is not None:
        return

    async def long_press(self, *, duration, variables=None):
        from testmu._v4._helpers.gesture import long_press as _gesture_long_press
        return await _gesture_long_press(self, duration=duration, variables=variables)

    long_press._testmu_gesture_method = True
    setattr(Locator, "long_press", long_press)


def _install_heal():
    try:
        from playwright.async_api import Locator
    except ModuleNotFoundError:
        _log.warning("playwright not installed — heal patch skipped, continuing without heal")
        return
    except ImportError as e:
        # playwright present but a transitive dep failed to load (e.g. greenlet DLL on Windows)
        _log.warning("playwright internals failed to load (%s) — heal patch skipped, continuing without heal", e)
        return
    try:
        install(Locator, HEAL_METHODS, _default_heal)
        _install_long_press(Locator)
        _log.debug("Heal patch installed on Locator")
    except Exception as e:
        _log.warning("heal patch installation failed (%s) — continuing without heal", e)


# Not installed at import: testmu._router.install_heal() patches Locator once
# with trampolines that hand off to the active mode's heal (this module's
# _default_heal for this mode). _install_heal() stays for direct callers.
