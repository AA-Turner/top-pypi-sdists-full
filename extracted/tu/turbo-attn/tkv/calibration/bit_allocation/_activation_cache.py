# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Activation caching and codec management for bit allocation."

from __future__ import annotations

from typing import Any


class _ActivationCache:
    "Capture layer-entry activations for resuming decoder forwards."

    def __init__(self, model):
        from tkv.calibration._model_layout import decoder_root

        root = decoder_root(model)
        self.model = model
        self.layers = root.layers
        self.final_norm = root.norm
        self.lm_head = model.lm_head
        self.cache: list[dict[int, Any]] = []
        self.kw_cache: list[dict[int, dict[str, Any]]] = []
        self.arg_cache: list[dict[int, tuple]] = []
        self._handles: list[Any] = []
        self._cur_chunk: int = -1

    def _make_pre_hook(self, layer_idx: int):
        def _hook(module, args, kwargs):
            ci = self._cur_chunk
            if ci < 0:
                return
            hs = args[0] if args else kwargs.get("hidden_states")
            if hs is None:
                return
            self.cache[ci][layer_idx] = hs.detach()
            if layer_idx not in self.kw_cache[ci]:
                self.kw_cache[ci][layer_idx] = {k: v for k, v in kwargs.items()}
                # Positional args beyond hidden_states (gemma-4 passes
                # per_layer_input positionally) are input-token-dependent
                # only, so caching them once per chunk is as sound as the
                # kwarg cache.
                self.arg_cache[ci][layer_idx] = tuple(
                    a.detach() if hasattr(a, "detach") else a for a in args[1:]
                )

        return _hook

    def install(self) -> None:
        self.remove()
        for li, layer in enumerate(self.layers):
            h = layer.register_forward_pre_hook(
                self._make_pre_hook(li),
                with_kwargs=True,
            )
            self._handles.append(h)

    def remove(self) -> None:
        for h in self._handles:
            h.remove()
        self._handles = []

    def reset(self, num_chunks: int) -> None:
        self.cache = [dict() for _ in range(num_chunks)]
        self.kw_cache = [dict() for _ in range(num_chunks)]
        self.arg_cache = [dict() for _ in range(num_chunks)]
        self._cur_chunk = -1

    def begin_chunk(self, ci: int) -> None:
        self._cur_chunk = ci

    def end_chunk(self) -> None:
        self._cur_chunk = -1

    def resume_forward(self, ci: int, from_layer: int, *, capture: bool = False):
        "Resume the decoder forward pass from a cached layer activation."
        import torch

        hs = self.cache[ci][from_layer]
        with torch.inference_mode():
            for li in range(from_layer, len(self.layers)):
                if capture and li > from_layer:
                    # Record the input to this layer under the candidate alloc.
                    self.cache[ci][li] = hs.detach()
                kw = self.kw_cache[ci].get(li, {})
                kw = {k: v for k, v in kw.items() if k != "hidden_states"}
                extra = self.arg_cache[ci].get(li, ())
                out = self.layers[li](hs, *extra, **kw)
                hs = out[0] if isinstance(out, tuple) else out
            hs = self.final_norm(hs)
            logits = self.lm_head(hs)
        return logits


class _CodecManager:
    "Manage codec hooks for layerwise KV allocations."

    def __init__(
        self,
        *,
        served: Any,
        layer_modules: dict[int, Any],
        head_dim: int,
        num_kv_heads: int,
        device: str,
        fresh_window: int = 0,
    ):
        from tkv.calibration.empirical_anchor import (
            _AllocationKVHook,
            _build_layer_codec,
        )

        self._build_layer_codec = _build_layer_codec
        self._Hook = _AllocationKVHook
        self.served = served
        self.layer_modules = layer_modules
        self.head_dim = head_dim
        self.num_kv_heads = num_kv_heads
        self.device = device
        # Serving-matched frame: keep the trailing ``fresh_window`` positions
        # raw in every roundtrip hook (mirrors the deployed fresh-diagonal
        # prefill). 0 = classic all-quantized frame.
        self.fresh_window = int(fresh_window)
        self.k_hooks: dict[int, Any] = {}
        self.v_hooks: dict[int, Any] = {}
        self.k_handles: dict[int, Any] = {}
        self.v_handles: dict[int, Any] = {}
        self.cur_alloc: dict[str, tuple[int, int]] = {}
        self._codec_cache: dict[tuple[str, int, int], tuple[Any, Any]] = {}

    def _layer_device(self, lid_str: str) -> str:
        "Return the compute device for this layer's codec."
        module = self.layer_modules.get(int(lid_str))
        k_proj = getattr(module, "k_proj", None) if module is not None else None
        if k_proj is not None:
            hook = getattr(k_proj, "_hf_hook", None)
            exec_device = getattr(hook, "execution_device", None)
            if exec_device is not None:
                return f"cuda:{exec_device}" if isinstance(exec_device, int) else str(exec_device)
            if hasattr(k_proj, "weight") and str(k_proj.weight.device) != "meta":
                return str(k_proj.weight.device)
        return self.device

    def _get_codec(self, lid_str: str, k_bits: int, v_bits: int):
        key = (lid_str, k_bits, v_bits)
        if key not in self._codec_cache:
            self._codec_cache[key] = self._build_layer_codec(
                served=self.served,
                layer_id=lid_str,
                k_bits=k_bits,
                v_bits=v_bits,
                head_dim=self.head_dim,
                device=self._layer_device(lid_str),
            )
        return self._codec_cache[key]

    def _layer_head_dim(self, lid_str: str) -> int:
        "Return this layer's head dimension from the served store."
        from tkv.bundle.schema import layer_head_dim

        return layer_head_dim(self.served.store, lid_str)

    def set_alloc(self, alloc: dict[str, tuple[int, int]]) -> None:
        self.clear()
        for lid_str, (kb, vb) in alloc.items():
            lid = int(lid_str)
            module = self.layer_modules.get(lid)
            if module is None:
                continue
            k_codec, v_codec = self._get_codec(lid_str, kb, vb)
            k_proj = getattr(module, "k_proj", None)
            v_proj = getattr(module, "v_proj", None)
            if k_proj is None or v_proj is None:
                continue
            layer_dim = self._layer_head_dim(lid_str)
            k_hook = self._Hook(
                k_codec, self.num_kv_heads, layer_dim, is_k=True, fresh_window=self.fresh_window
            )
            v_hook = self._Hook(
                v_codec, self.num_kv_heads, layer_dim, is_k=False, fresh_window=self.fresh_window
            )
            self.k_hooks[lid] = k_hook
            self.v_hooks[lid] = v_hook
            self.k_handles[lid] = k_proj.register_forward_hook(k_hook)
            self.v_handles[lid] = v_proj.register_forward_hook(v_hook)
        self.cur_alloc = dict(alloc)

    def swap_layer(self, lid_str: str, k_bits: int, v_bits: int) -> tuple[int, int]:
        lid = int(lid_str)
        old = self.cur_alloc[lid_str]
        if old == (k_bits, v_bits):
            return old
        k_codec, v_codec = self._get_codec(lid_str, k_bits, v_bits)
        self.k_hooks[lid].codec = k_codec
        self.v_hooks[lid].codec = v_codec
        self.cur_alloc[lid_str] = (k_bits, v_bits)
        return old

    def apply(self, alloc: dict[str, tuple[int, int]]) -> None:
        if set(alloc.keys()) != set(self.cur_alloc.keys()):
            self.set_alloc(alloc)
            return
        for lid_str, (kb, vb) in alloc.items():
            if self.cur_alloc.get(lid_str) != (kb, vb):
                self.swap_layer(lid_str, kb, vb)

    def invalidate_codecs(self) -> None:
        "Refresh cached codecs and codecs held by installed hooks."
        self._codec_cache.clear()
        for lid, k_hook in self.k_hooks.items():
            lid_str = str(lid)
            k_codec, v_codec = self._get_codec(lid_str, *self.cur_alloc[lid_str])
            k_hook.codec = k_codec
            self.v_hooks[lid].codec = v_codec

    def apply_fp8(self) -> None:
        "Install fp8 round-trip hooks on KV projection layers."
        import torch

        self.clear()

        fresh = self.fresh_window

        def _mk_fp8_hook():
            def _hook(_module, _inputs, output):
                T = output.shape[1]
                if fresh > 0 and T <= fresh:
                    return output
                out = output.to(torch.float8_e4m3fn).to(output.dtype)
                if fresh > 0:
                    out[:, T - fresh :, :] = output[:, T - fresh :, :]
                return out

            return _hook

        for lid, module in self.layer_modules.items():
            k_proj = getattr(module, "k_proj", None)
            v_proj = getattr(module, "v_proj", None)
            if k_proj is None or v_proj is None:
                continue
            self.k_handles[lid] = k_proj.register_forward_hook(_mk_fp8_hook())
            self.v_handles[lid] = v_proj.register_forward_hook(_mk_fp8_hook())
        # sentinel alloc so a subsequent apply() of a real alloc reinstalls
        # cleanly (key set differs → full set_alloc, never an O(1) swap).
        self.cur_alloc = {"__fp8__": (8, 8)}

    def clear(self) -> None:
        for h in self.k_handles.values():
            h.remove()
        for h in self.v_handles.values():
            h.remove()
        self.k_hooks.clear()
        self.v_hooks.clear()
        self.k_handles.clear()
        self.v_handles.clear()
        self.cur_alloc = {}
