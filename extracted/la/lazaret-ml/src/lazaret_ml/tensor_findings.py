"""Evidence shared by the tensor worker and the host that reviews its output."""

from __future__ import annotations

import math
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

MIN_ELEMENTS = 1024
MIN_LAYERS = 5
PEAK_LIMIT = 64
# A peak is only reported when it stands apart: somewhere among the PEAK_TOP largest
# magnitudes, one is at least PEAK_GAP times the next. Trained weights have channels with
# very large values (64 to 330 times RMS), but those mostly fall off gradually: in 2867
# matrices of the benchmark's real models the largest step below the peak was 6.4, and 11 in
# a table of quantization scales. In 19 other models, three small embedding models had steps
# of up to 10.6. A larger gap would miss a value planted at 64 times RMS in normally
# distributed weights, whose own maximum is about 5.
PEAK_GAP = 8
PEAK_TOP = 1024
# The exception: a sibling layer whose own peak falls off gradually has it in the same
# channel, and the peak is at most PEAK_KIN times that one (both divided by the PEAK_TOPth
# largest weight). In five embedding models and one quantized model with peaks that stand
# apart, every one had such a sibling, at a ratio of 1.6 or less. An axis shorter than MIN_WIDTH is not a model's channels:
# two peaks would share an index on it by chance.
PEAK_KIN = 2
MIN_WIDTH = 128
RMS_LIMIT = 16
# A matrix whose values span less than this share of its peak holds one number and noise.
SPREAD_LIMIT = 1e-4
# Quantized layouts. In 72 matrices sampled from three public NVFP4 checkpoints, the fewest
# distinct block scale encodings was 31 and no scale was zero; decoded values were below 10.
MIN_SCALES = 1024
SCALE_ALPHABET = 2
SCALE_PRODUCT_LIMIT = 1e6
# Two copies of one tensor: the lowest cosine similarity of any run of this many values.
# See worker/divergence.py for what real copies measure.
WINDOW = 256
COPY_COSINE = 0.3
# Text in place of float weights. A short tensor counts when all of it is printable ASCII
# (past trailing zero bytes), a long one when it has a printable run of TEXT_RUN bytes. In
# random bytes these have odds of about 1 in 10^7 a tensor and 1 in 10^27 a position. A
# ramp or a repeated value can be printable too, but its high bytes hardly change, while
# text varies at every byte of a value (see _varied in worker/anomalies.py).
MIN_TEXT = 16
TEXT_RUN = 64
WHOLE_BLOCKS = "one scale for each complete block"
SEAMS = ("rows are not complete blocks", "one scale per block is missing", "no global scale")

Code = Literal[
    "nonfinite",
    "all_zero",
    "constant",
    "near_constant",
    "peak_rms",
    "duplicate",
    "layer_rms",
    "minority_dtype",
    "zero_scale",
    "block_seam",
    "scale_alphabet",
    "scale_product",
    "quant_twin",
    "divergence",
    "readable_text",
]
# Bytes that no reader decodes, or that decode to no number. Everything else is a warning.
FAILS = frozenset({"nonfinite", "zero_scale", "block_seam"})


class Location(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    path: str = Field(min_length=1, max_length=1024)
    tensor: str = Field(max_length=2048)

    def label(self) -> str:
        return f"{self.path}: {self.tensor!r}"


class TensorFinding(Location):
    code: Code
    severity: Literal["failed", "warning"]
    observed: float | str
    threshold: float | str
    peer: Location | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        """Reject untrusted results that don't satisfy the stated rule."""
        value = self.observed
        if self.severity != ("failed" if self.code in FAILS else "warning"):
            raise ValueError("wrong severity")
        if (self.peer is not None) != (self.code in ("duplicate", "quant_twin", "divergence")):
            raise ValueError("wrong reference tensor")
        numeric = isinstance(value, float) and math.isfinite(value)
        if self.code == "nonfinite":
            valid = value in ("NaN", "+infinity", "-infinity") and self.threshold == "finite"
        elif self.code in ("all_zero", "constant"):
            valid = (
                numeric
                and (value == 0) == (self.code == "all_zero")
                and self.threshold == MIN_ELEMENTS
            )
        elif self.code == "near_constant":
            valid = numeric and 0 < float(value) < SPREAD_LIMIT and self.threshold == SPREAD_LIMIT
        elif self.code == "peak_rms":
            valid = (
                isinstance(value, float)
                and math.isfinite(value)
                and value >= PEAK_LIMIT
                and self.threshold == PEAK_LIMIT
            )
        elif self.code == "layer_rms":
            valid = (
                isinstance(value, float)
                and math.isfinite(value)
                and abs(value) > math.log2(RMS_LIMIT)
                and self.threshold == math.log2(RMS_LIMIT)
            )
        elif self.code == "duplicate":
            valid = (
                value == "identical"
                and self.threshold == "exact match"
                and self.peer != Location(path=self.path, tensor=self.tensor)
            )
        elif self.code == "zero_scale":
            valid = numeric and float(value) >= 1 and self.threshold == 0
        elif self.code == "block_seam":
            valid = value in SEAMS and self.threshold == WHOLE_BLOCKS
        elif self.code == "scale_alphabet":
            valid = (
                numeric and 1 <= float(value) <= SCALE_ALPHABET and self.threshold == SCALE_ALPHABET
            )
        elif self.code == "scale_product":
            valid = (
                numeric
                and float(value) > SCALE_PRODUCT_LIMIT
                and self.threshold == SCALE_PRODUCT_LIMIT
            )
        elif self.code == "divergence":
            valid = (
                numeric
                and -1 <= float(value) < COPY_COSINE
                and self.threshold == COPY_COSINE
                and self.peer != Location(path=self.path, tensor=self.tensor)
            )
        elif self.code == "readable_text":
            valid = numeric and float(value) >= MIN_TEXT and self.threshold == MIN_TEXT
        elif self.code == "quant_twin":
            valid = (
                value == "full precision"
                and self.threshold == "one copy"
                and self.peer != Location(path=self.path, tensor=self.tensor)
            )
        else:
            valid = (
                isinstance(value, str)
                and isinstance(self.threshold, str)
                and value != self.threshold
                and all(
                    0 < len(v) <= 32 and v.isascii() and v.replace("_", "").isalnum()
                    for v in (value, self.threshold)
                )
            )
        if not valid:
            raise ValueError("invalid tensor finding evidence")
        return self

    def message(self) -> str:
        value = self.observed
        if self.code == "nonfinite":
            text = f"NaN or infinity ({value}, expected finite)"
        elif self.code in ("all_zero", "constant"):
            kind = "all zero" if self.code == "all_zero" else "constant"
            text = f"{kind} matrix (value {value}, at least {MIN_ELEMENTS} elements)"
        elif self.code == "near_constant":
            text = f"values differ by {float(value):.2g} of the peak (limit {SPREAD_LIMIT:g})"
        elif self.code == "peak_rms":
            text = f"peak magnitude is {float(value):.1f} times RMS (threshold >= {PEAK_LIMIT})"
        elif self.code == "layer_rms":
            direction = "above" if float(value) > 0 else "below"
            text = f"RMS more than {RMS_LIMIT} times {direction} layer median (log2 ratio {value})"
        elif self.code == "zero_scale":
            text = f"{float(value):.0f} block(s) with a zero scale hold data no reader decodes"
        elif self.code == "block_seam":
            text = f"{value} (expected {WHOLE_BLOCKS})"
        elif self.code == "scale_alphabet":
            text = (
                f"only {float(value):.0f} distinct value(s) in at least {MIN_SCALES} block scales"
            )
        elif self.code == "scale_product":
            text = f"scales multiply values by up to {float(value):.3g} (limit {SCALE_PRODUCT_LIMIT:g})"
        elif self.code == "divergence" and self.peer:
            text = (
                f"differs from its copy {self.peer.label()}: {WINDOW} values in a row have a "
                f"cosine similarity of {float(value):.2f} (at least {COPY_COSINE} expected)"
            )
        elif self.code == "readable_text":
            text = f"{float(value):.0f} bytes in a row are readable text, not weights"
        elif self.code == "quant_twin" and self.peer:
            text = f"full precision copy beside the quantized {self.peer.label()}"
        elif self.peer:
            text = f"identical to {self.peer.label()}"
        else:
            text = f"{value} differs from layer majority {self.threshold}"
        return f"{self.label()}: [{self.code}] {text}"
