# SPDX-License-Identifier: Apache-2.0
"Tests that int8 prefill launches do not read os.environ."

from __future__ import annotations

import collections.abc
import os
import sys

import pytest
import torch

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")


class _NoEnv(collections.abc.MutableMapping):
    def _refuse(self, *_a, **_k):
        raise AssertionError("the int8 prefill launch path read os.environ")

    __getitem__ = __setitem__ = __delitem__ = __iter__ = __len__ = _refuse
    __contains__ = get = copy = items = keys = values = _refuse


def _launch_kwargs(s_q: int, cached: int, device):
    here = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..")
    sys.path.insert(0, os.path.join(here, "tests", "kernels"))
    from prefill_split_race import build

    return build(s_q, cached, 1, 24, 4, 256, 4, device)


@pytest.mark.parametrize("split", ["auto", "off", "4"])
@pytest.mark.parametrize("s_q,cached", [(128, 16384), (2048, 16384)])
def test_launch_reads_no_environment(monkeypatch, split, s_q, cached):
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    device = torch.device("cuda:0")
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", split)
    monkeypatch.setenv("TKV_PREFILL_ROUTE_RECEIPT", "1")
    ti8.refresh_env_cache()
    kw = _launch_kwargs(s_q, cached, device)
    with force_turbo_attn_int8(True):
        # warm: compile, cost measurement and scratch growth are first-call work
        turbo_prefill_from_paged_cache_varlen(**kw)
        torch.cuda.synchronize()
        real = os.environ
        monkeypatch.setattr(os, "environ", _NoEnv())
        try:
            out = turbo_prefill_from_paged_cache_varlen(**kw)
        finally:
            # torch.cuda.synchronize() itself reads the environment, so the
            # guard covers the launch only and the sync runs after it.
            monkeypatch.setattr(os, "environ", real)
        torch.cuda.synchronize()
    assert torch.isfinite(out.float()).all()
