# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Multi-step draft-decode backend for the TKV attention backend."

from __future__ import annotations

from typing import Any

from tkv.integrations.sglang.backend import TkvAttnBackend


class TkvMultiStepDraftBackend:
    "One :class:`TkvAttnBackend` per draft-decode step."

    def __init__(self, model_runner: Any, topk: int, speculative_num_steps: int) -> None:
        self.model_runner = model_runner
        self.topk = int(topk)
        self.speculative_num_steps = int(speculative_num_steps)
        self.attn_backends = [
            TkvAttnBackend(
                model_runner,
                speculative_step_id=i,
                topk=self.topk,
                speculative_num_steps=self.speculative_num_steps,
            )
            for i in range(self.speculative_num_steps - 1)
        ]

    # ── SGLang multi-step draft-backend SPI ───────────────────────────
    # (consumed by eagle_worker_v2.draft / EAGLEDraftCudaGraphRunner)

    def init_forward_metadata(self, forward_batch: Any) -> None:
        for backend in self.attn_backends:
            backend.init_forward_metadata(forward_batch)

    def init_cuda_graph_state(self, max_bs: int, max_num_tokens: int) -> None:
        for backend in self.attn_backends:
            backend.init_cuda_graph_state(max_bs, max_num_tokens)

    def init_forward_metadata_out_graph(
        self,
        forward_batch: Any,
        in_capture: bool = False,
    ) -> None:
        from sglang.srt.model_executor.forward_batch_info import (
            ForwardMode,
            build_inner_fb_view,
        )

        assert forward_batch.spec_info is not None
        assert forward_batch.spec_info.is_draft_input()

        inner_fb = build_inner_fb_view(
            forward_batch,
            bs=forward_batch.batch_size,
            forward_mode=ForwardMode.DECODE,
            encoder_lens=getattr(forward_batch, "encoder_lens", None),
        )
        for backend in self.attn_backends:
            backend.init_forward_metadata_out_graph(inner_fb, in_capture=in_capture)

    def init_forward_metadata_in_graph(self, forward_batch: Any) -> None:
        for backend in self.attn_backends:
            backend.init_forward_metadata_in_graph(forward_batch)
