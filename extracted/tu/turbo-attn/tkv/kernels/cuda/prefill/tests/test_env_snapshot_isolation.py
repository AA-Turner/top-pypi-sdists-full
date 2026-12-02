# SPDX-License-Identifier: Apache-2.0
"Tests that environment snapshots do not leak between tests."

from __future__ import annotations

import pytest

dispatch = pytest.importorskip("tkv.kernels.cuda.prefill.turbo_prefill_dispatch")

ENV = "TKV_PREFILL_LPT"

#: The registry's default for :data:`ENV`, read through the registry
#: rather than repeated here so the two cannot drift.
DEFAULT = pytest.importorskip("tkv.config").TKV_FLAGS["prefill_lpt"].default


def test_1_a_test_pins_the_dispatcher_flag(monkeypatch):

    monkeypatch.delenv(ENV, raising=False)
    dispatch.refresh_env_cache()
    baseline = dispatch._ENV_PREFILL_LPT
    pin = "0" if baseline != "0" else "1"
    monkeypatch.setenv(ENV, pin)
    dispatch.refresh_env_cache()
    assert dispatch._ENV_PREFILL_LPT == pin != baseline


def test_2_the_next_test_reads_the_real_env():

    assert dispatch._ENV_PREFILL_LPT == DEFAULT, (
        f"{ENV} is not set, yet the dispatcher still holds "
        f"{dispatch._ENV_PREFILL_LPT!r}: the previous test's pin "
        "outlived its monkeypatch. Every test after it measures that pin."
    )
