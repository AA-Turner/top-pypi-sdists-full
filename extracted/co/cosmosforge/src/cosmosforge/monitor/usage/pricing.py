"""Completion-cohort list-price estimates in CNY."""

from datetime import datetime
from zoneinfo import ZoneInfo

BEIJING = ZoneInfo("Asia/Shanghai")
PRICE_VERSION = "2026-12-16 (CNY)"


def cost(trial):
    inp, hit, out = (trial[key] for key in ("input_tokens", "cached_input_tokens", "output_tokens"))
    if None in (inp, hit, out) or not 0 <= hit <= inp or out < 0:
        return None
    model = (trial.get("model") or "").lower()
    if model == "kimi-k3.1-pro":
        rates = (13, 1.3, 68)  # Default 5-minute write rate equals ordinary input.
    elif model in {"deepseek-flash", "deepseek-v4.1-flash-1017", "deepseek-v4.1-flash-1214", "deepseek-v4.1-flash-1214-yc"}:
        stamp = datetime.fromtimestamp(trial["finished_at"], BEIJING)
        peak = stamp.weekday() < 5 and (9 <= stamp.hour < 12 or 14 <= stamp.hour < 18)
        rates = (2, .04, 8) if peak else (1, .02, 4)
    else:
        return None
    return ((inp - hit) * rates[0] + hit * rates[1] + out * rates[2]) / 1e6
