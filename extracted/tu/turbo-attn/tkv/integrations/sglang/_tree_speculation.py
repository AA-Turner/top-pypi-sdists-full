# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Provides tree-speculation masks and draft-tree decode metadata."

from __future__ import annotations

from typing import Any

import torch
from sglang.srt.layers.attention.verify_mask import VerifyMask
from sglang.srt.speculative import ngram_worker
from sglang.srt.speculative.eagle_utils import TreeMaskMode

from tkv.integrations.sglang._args import cuda_graph_max_bs
from tkv.integrations.sglang._recent_ring import max_running
from tkv.integrations.sglang._tree_mask import tree_ancestor_mask


class TreeSpeculationMixin:
    def _init_tree_verify(self, runner: Any, sa: Any, spec_alg: Any) -> None:
        """Decide what tree speculation this backend verifies and, for EAGLE, name its mask buffer."""
        self._ngram_verify = (
            spec_alg is not None and str(getattr(spec_alg, "name", spec_alg)).upper() == "NGRAM"
        )
        # NGRAM builds its own FULL_MASK buffer; EAGLE writes into the buffer this
        # backend names, in the compact layout (one ``M x M`` tree per request) so
        # the step neither allocates nor sizes a buffer by context length.
        self._verify_mask: VerifyMask | None = None
        if self._tree_verify and not self._ngram_verify:
            max_bs = max(max_running(runner), cuda_graph_max_bs(sa))
            self._verify_mask = VerifyMask(
                buffer=torch.zeros(
                    max_bs * self._mtp_verify_block_m**2, dtype=torch.bool, device=self.device
                ),
                mode=TreeMaskMode.QLEN_ONLY,
                max_bs=max_bs,
                is_read=True,
            )

    @property
    def verify_mask(self) -> VerifyMask | None:
        "The optional buffer for EAGLE tree verification."
        return self._verify_mask

    def _tree_mask_layout_is_full(self) -> bool:
        """Whether this run's ``custom_mask`` carries the prefix columns (NGRAM's)."""
        return self._ngram_verify and ngram_worker.USE_FULL_MASK and not ngram_worker._is_cpu

    def _verify_tree_mask(
        self, forward_mode: Any, spec_info: Any | None, seq_lens: torch.Tensor, bs: int
    ) -> torch.Tensor | None:
        "Returns the ancestor mask for tree verification, or None; raises if its custom mask is missing."
        if not self._tree_verify or not forward_mode.is_target_verify():
            return None
        custom_mask = getattr(spec_info, "custom_mask", None)
        if custom_mask is None:
            raise RuntimeError(
                "TKV/SGLang: a tree speculative verify batch carries no custom_mask; "
                "attending it as a chain would accept wrong tokens."
            )
        return tree_ancestor_mask(
            custom_mask,
            seq_lens,
            bs,
            int(spec_info.draft_token_num),
            full_layout=self._tree_mask_layout_is_full(),
        )

    def _rows_of(self, forward_mode: Any, spec_info: Any | None) -> int:
        "Returns the decode rows per request."
        tree = self._draft_tree_of(forward_mode, spec_info)
        return tree[0] if tree is not None else 1

    def _draft_tree_of(self, forward_mode: Any, spec_info: Any | None) -> tuple[int, int] | None:
        "Returns draft-tree parameters for decode batches, or None."
        if self._draft_tree is None or spec_info is None:
            return None
        if forward_mode is None or not forward_mode.is_decode_or_idle():
            return None
        return self._draft_tree

    @staticmethod
    def _tree_kwargs(meta: Any, forward_batch: Any) -> dict[str, torch.Tensor]:
        mask = getattr(meta, "_tq_ancestor_mask", None)
        if mask is None or not forward_batch.forward_mode.is_target_verify():
            return {}
        return {"ancestor_mask": mask}
