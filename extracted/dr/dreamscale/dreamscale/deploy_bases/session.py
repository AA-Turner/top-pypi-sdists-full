"""What every exported base's session deployment shares (docs/plans/
2026-11-28-deployments-shared-layer/design.md §5.8): the deployment block the server sends
with a session, read for the keys every base reads (``parse_deployment_core``); its RTC
setting, checked against what the checkpoint runs (``check_rtc``); and the session's contract,
sealed against the server's resolved runtime (``build_runtime_contract``).

A base's ``dreamscale.policy.<family>_deployment`` module keeps what is its own: its parsed
class (the fields its sessions read), its bounds (its Core contract module's), the refusals only
it words and the contract fields only it sets.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from dreamscale_core.deploy_errors import incomplete_contract

# The keys every exported base's block carries, read as they are: each base checks them
# against its own bounds.
CORE_KEYS = ("id", "state_dim", "action_dim", "executed_actions", "action_hz", "action_space")


def parse_deployment_core(response: Any, *, base_model: str, label: str,
                          keys: Sequence[str] = (), camera: Callable[[Any], Any] | None = None,
                          extra: Callable[[dict[str, Any]], Mapping[str, Any]] | None = None,
                          source_format: str | None = None) -> dict[str, Any]:
    """The block's ``CORE_KEYS`` and the base's own ``keys`` (in the base's order, then any
    core key it didn't name), its ``cameras`` each read by ``camera`` where the base reads
    them, and what ``extra`` reads of the block (its value for a key replacing the one read as
    it is). Refuses a block that isn't ``base_model``'s (or, where the base names one,
    ``source_format``'s), and one that lacks any of those keys (its refusal names the first
    missing) or that they can't read.
    """
    if not isinstance(response, dict) or response.get("base_model") != base_model or (
        source_format is not None
        and response.get("source_format", source_format) != source_format
    ):
        raise ValueError(f"the server returned no {label} deployment contract")
    try:
        return {
            **{key: response[key] for key in dict.fromkeys((*keys, *CORE_KEYS))},
            **({"cameras": tuple(camera(item) for item in response["cameras"])}
               if camera is not None else {}),
            **(extra(response) if extra is not None else {}),
        }
    except (KeyError, TypeError, ValueError) as error:
        raise incomplete_contract(label, error) from error


def check_rtc(label: str, method: Any, max_delay: Any, caps: Mapping[str, int]) -> None:
    """Refuses an RTC setting the deployment can't run: off with a prefix cap, or a method other
    than off and ``caps``' (each method the checkpoint runs, with the most prefix rows it takes)
    or a cap outside 1 to the method's."""
    if method == "off":
        if max_delay is not None:
            # A label a vowel starts (Isaac 0.5) reads "an".
            article = "an" if label.startswith(("A", "E", "I", "O", "U")) else "a"
            raise ValueError(f"{article} {label} deployment with RTC off has no prefix cap")
        return
    cap = caps.get(method) if isinstance(method, str) else None
    if cap is None or type(max_delay) is not int or not 1 <= max_delay <= cap:
        raise ValueError(f"the server returned an unknown RTC setting {method!r} for this "
                         f"{label} deployment")


def build_runtime_contract(resolved: Any, deployment: Any, *, label: str,
                           rtc_contract: str | None, hold_behavior: str,
                           chunk_size: int | None = None, **fields: Any) -> Any:
    """The session's contract: the deployment's sealed one, refused where the server's resolved
    runtime differs from it. It runs the deployment's rate, fixed, its widths and action space,
    ``hold_behavior`` between chunks, and its executed_actions rows of each answer's
    ``chunk_size`` (executed_actions where the base returns no more), under ``rtc_contract``
    (None: RTC off). ``fields`` are the base's own RuntimeContract fields, beside or in place
    of those."""
    from dreamscale.policy.runtime.contract import RuntimeContract, _optional_attr

    chunk = deployment.executed_actions if chunk_size is None else chunk_size
    expected = {
        "backend": "pytorch",
        "rtc": "off" if rtc_contract is None else "on",
        "rtc_contract": rtc_contract,
        "action_hz": deployment.action_hz,
        "chunk_size": chunk,
        "action_dim": deployment.action_dim,
        "action_space": deployment.action_space,
        "hold_behavior": hold_behavior,
    }
    if any(_optional_attr(resolved, key) != value for key, value in expected.items()):
        raise ValueError(f"{label} runtime differs from the deployment's sealed contract")
    return RuntimeContract(**{
        "action_hz": float(deployment.action_hz),
        "chunk_size": chunk,
        "action_dim": deployment.action_dim,
        "action_space": deployment.action_space,
        "hold_behavior": hold_behavior,
        "fixed_rate": True,
        "execution_horizon": deployment.executed_actions,
        **fields,
    })
