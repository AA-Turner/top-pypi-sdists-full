"Tests capture safety of the native int8 verify route."

from __future__ import annotations

import pytest
import torch
import torch.utils.cpp_extension as cpp_ext

from tkv.kernels.cuda.prefill import split_scratch as ss
from tkv.kernels.cuda.prefill import turbo_attn_int8 as native
from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M, pool_arena_splits
from tkv.runtime import _autotune_cache
from tkv.runtime.attend import verify_split_sweep as sweep
from tkv.runtime.attend import verify_split_table as vst
from tkv.runtime.attend.prewarm import _probe_codebook, prewarm_prefill_kernels
from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

FLAG = "TKV_PREFILL_INT8"
HQ, HKV, D, PAGE, BLOCK_M = 24, 4, 256, 16, 8
BATCH, SPLITS = 4, 16
CONTEXTS = [2000, 300, 4100, 16]


@pytest.fixture
def device():
    return torch.device("cuda", torch.cuda.current_device())


@pytest.fixture
def native_on(monkeypatch):
    monkeypatch.setenv(FLAG, "1")
    monkeypatch.delenv("TKV_MTP_PREFILL_SPLIT", raising=False)


def _shape(device, **over) -> vst.VerifyShape:
    kw = dict(
        num_kv_heads=HKV,
        num_q_heads=HQ,
        head_dim=D,
        block_m=BLOCK_M,
        k_bw=4,
        v_bw=4,
        vq_k=False,
        vq_v=False,
        sliding_window=0,
        tile_m=PREFILL_VERIFY_TILE_M,
        device=device,
    )
    kw.update(over)
    return vst.VerifyShape.for_codec(**kw)


@pytest.fixture
def verify_call(device, native_on):
    "Builds a verify callback and codebook for capture tests."
    cent = _probe_codebook(4, False).to(device).contiguous().float()
    timer = sweep._GraphTimer(
        _shape(device),
        device=device,
        page_size=PAGE,
        dtype=torch.bfloat16,
        k_centroids=cent,
        v_centroids=cent,
    )
    ss.release_split_scratch()
    # As a served boot does (split_demand.verify_split_demand): the arena holds
    # the partials a pooled verify's longest sequence can take.
    ss.reserve_split_scratch(
        num_splits=pool_arena_splits(SPLITS, num_seqs=BATCH, num_kv_heads=HKV, device=device),
        num_tokens=BATCH * BLOCK_M,
        num_heads=HQ,
        head_dim=D,
        device=device,
    )
    run = timer._build(BATCH, CONTEXTS)
    yield run, cent
    ss.release_split_scratch()


def _spy(monkeypatch, module, name, calls: list[bool] | None = None):
    calls = [] if calls is None else calls
    real = getattr(module, name)

    def wrapped(*a, **k):
        calls.append(torch.cuda.is_current_stream_capturing())
        return real(*a, **k)

    monkeypatch.setattr(module, name, wrapped)
    return calls


def _spy_loads(monkeypatch):
    "Tracks module builds, imports, and variant binding."
    from tkv.kernels import _devmod

    calls = _spy(monkeypatch, cpp_ext, "load_inline")
    _spy(monkeypatch, _devmod, "prefill_variant", calls)
    _spy(monkeypatch, _devmod, "decode_variant", calls)
    return _spy(monkeypatch, cpp_ext, "_import_module_from_library", calls)


def _capture(run, splits):
    for _ in range(2):
        run(splits)
    torch.cuda.synchronize()
    g = torch.cuda.CUDAGraph()
    before = torch.cuda.memory_allocated()
    with torch.cuda.graph(g):
        captured = run(splits)
    pinned = torch.cuda.memory_allocated() - before
    return g, captured, pinned


def test_capture_replays_bit_identical_to_eager_on_the_native_route(
    verify_call, monkeypatch, device
):
    run, _ = verify_call
    launched = _spy(monkeypatch, native, "turbo_attn_int8_paged_varlen")
    eager = run(SPLITS).clone()
    assert launched, "the flag did not route the verify launch to the native kernel"
    assert torch.equal(eager, run(SPLITS)), "eager is not deterministic; capture cannot be judged"
    g, captured, _ = _capture(run, SPLITS)
    assert launched[-1], "the captured call did not run the native kernel"
    captured.zero_()
    g.replay()
    torch.cuda.synchronize()
    assert torch.equal(captured, eager), "graph replay differs from the eager call"
    g.replay()
    torch.cuda.synchronize()
    assert torch.equal(captured, eager), "a second replay differs: state leaks between replays"
    monkeypatch.setenv(FLAG, "0")
    ref = run(SPLITS)
    rel = ((ref.float() - eager.float()).norm() / ref.float().norm()).item()
    assert rel < 0.03, f"native verify output is not attention (rel-L2 vs CuTeDSL {rel:.4f})"


def test_partials_come_from_the_arena_and_the_graph_pins_it(verify_call, device):
    run, _ = verify_call
    arena = ss._ARENAS[str(device)]
    assert not arena.recorded
    _, _, pinned = _capture(run, SPLITS)
    partial_bytes = SPLITS * BATCH * BLOCK_M * HQ * D * 4
    held = pool_arena_splits(SPLITS, num_seqs=BATCH, num_kv_heads=HKV, device=device)
    assert (held, BATCH * BLOCK_M, HQ, D) in arena.views, (
        f"no arena view of the verify shape among {sorted(arena.views)}"
    )
    assert arena.recorded, "the capture did not go through the arena"
    assert pinned < partial_bytes, (
        f"the graph pinned {pinned} bytes of per-call allocations, at least the "
        f"{partial_bytes}-byte partials: the workspace is not the arena's"
    )
    with pytest.raises(RuntimeError, match="captured graph already holds"):
        ss.reserve_split_scratch(
            num_splits=64, num_tokens=BATCH * BLOCK_M, num_heads=HQ, head_dim=D, device=device
        )


def test_nothing_builds_or_fits_inside_the_capture(verify_call, monkeypatch):
    run, _ = verify_call
    # ``compile_kernel`` is on the per-call path and answers from its
    # in-memory cache; the build itself is torch's ``load_inline``.
    built = _spy_loads(monkeypatch)
    fitted = _spy(monkeypatch, native, "build_luts")
    run(SPLITS)  # the eager prewarm owns any build and any LUT fit
    _capture(run, SPLITS)
    assert not any(built), "the cpp extension was built inside the capture"
    assert not any(fitted), "the LUT fit (a host sync) ran inside the capture"


def test_the_prewarm_builds_the_native_verify_module_before_any_capture(
    device, native_on, monkeypatch
):
    # There are two process-local caches: ``_MODULES`` memoizes the resolved
    # native module, while ``_module_cache`` records modules returned by the
    # shared JIT loader. Clear both so this assertion proves the prewarm itself
    # resolves the module instead of reusing one warmed by an earlier test.
    monkeypatch.setattr(native, "_MODULES", {})
    monkeypatch.setattr(native, "_module_cache", {})
    built = _spy_loads(monkeypatch)
    report = prewarm_prefill_kernels(
        device=device,
        head_dim=D,
        num_q_heads=HQ,
        num_kv_heads=HKV,
        page_size=PAGE,
        k_bit_width=4,
        v_bit_width=4,
        mtp_block_m=BLOCK_M,
        mtp_num_seqs=(1, BATCH),
    )
    labels = [label for label, _ in report.variants]
    verify = [lab for lab in labels if "/verify/" in lab]
    assert verify and all("/turbo_attn_int8" in lab for lab in verify), verify
    assert not report.skipped, report.skipped
    assert any(key[0] == D for key in native._module_cache), "the served module is not built"
    assert built and not any(built), "the prewarm loaded the module, outside any capture"


def test_the_boot_sweep_drives_the_native_kernel_and_keys_its_record_on_it(
    device, native_on, monkeypatch, tmp_path, caplog
):
    caplog.set_level("DEBUG", logger=sweep.__name__)
    caplog.set_level("DEBUG", logger=vst.__name__)
    caplog.set_level("DEBUG", logger=native.__name__)
    monkeypatch.setattr(vst, "_VERIFY_TABLES", {})
    monkeypatch.setattr(vst, "_VERIFY_PICK_EMITTED", set())
    monkeypatch.setattr(_autotune_cache, "_AUTOTUNE_DISK_DIR", tmp_path)
    launched = _spy(monkeypatch, native, "turbo_attn_int8_paged_varlen")
    geometry = dict(
        num_kv_heads=HKV,
        num_q_heads=HQ,
        head_dim=D,
        block_m=BLOCK_M,
        k_bw=4,
        v_bw=4,
        device=device,
        page_size=PAGE,
        max_num_seqs=2,
        max_context_len=1024,
    )
    table = sweep.tune_codec_verify_splits(**geometry)
    assert table and set(table) == {1, 2}
    assert launched, "the sweep timed the CuTeDSL kernel, not the native one"
    # The sweep's timer captures its own private graphs, after eager
    # warm-ups: the first native launch of the process must be the eager one.
    assert not launched[0], "the sweep's first native launch was inside a capture"
    observed_messages = [
        record.getMessage()
        for record in caplog.records
        if record.name in {sweep.__name__, vst.__name__, native.__name__}
        and record.levelname in ("DEBUG", "INFO")
    ]
    assert any("swept" in message for message in observed_messages)
    assert not any("fallback to CuTeDSL" in message for message in observed_messages)
    records = list(tmp_path.glob("verify-splits-*.json"))
    assert len(records) == 1 and vst.ROUTE_TURBO_ATTN_INT8 in records[0].read_text()
    shape = _shape(device)
    assert shape.route == vst.ROUTE_TURBO_ATTN_INT8
    splits = mtp_verify_num_splits(
        num_seqs=2,
        block_m=BLOCK_M,
        gqa_ratio=HQ // HKV,
        num_kv_heads=HKV,
        tile_m=PREFILL_VERIFY_TILE_M,
        device=device,
        head_dim=D,
        shape=shape,
    )
    assert splits == table[2]
    assert any(
        record.name == vst.__name__
        and record.levelname == "DEBUG"
        and "source=table" in record.getMessage()
        for record in caplog.records
    )

    # The same deployment with the flag off is another kernel: its own sweep.
    monkeypatch.setenv(FLAG, "0")
    n_native = len(launched)
    assert vst.published_verify_split_table(_shape(device)) is None
    assert sweep.tune_codec_verify_splits(**geometry)
    assert len(launched) == n_native, "the CuTeDSL sweep ran the native kernel"
    assert len(list(tmp_path.glob("verify-splits-*.json"))) == 2, "one record per route"


def test_the_verify_call_launches_no_fill_or_copy(verify_call):
    "Checks verify calls launch no fill or copy kernels."
    run, _ = verify_call
    run(SPLITS)
    torch.cuda.synchronize()
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CUDA]) as prof:
        run(SPLITS)
        torch.cuda.synchronize()
    names = [
        e.name for e in prof.events() if e.device_type == torch.autograd.DeviceType.CUDA and e.name
    ]
    assert any("ni8_prefill_kernel" in n for n in names), names
    glue = [
        n
        for n in names
        if any(k in n.lower() for k in ("elementwise_kernel", "memset", "memcpy", "cub::"))
    ]
    assert not glue, f"the verify call launches glue kernels: {glue}"
