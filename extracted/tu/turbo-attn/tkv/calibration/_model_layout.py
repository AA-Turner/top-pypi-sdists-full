# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve decoder modules across Hugging Face model architectures."

from __future__ import annotations

_DECODER_ROOT_PATHS = ("model", "model.language_model", "language_model")


def decoder_root(model):
    """Return the text-decoder module owning ``.layers`` and ``.norm``."""
    for path in _DECODER_ROOT_PATHS:
        obj = model
        for attr in path.split("."):
            obj = getattr(obj, attr, None)
            if obj is None:
                break
        if obj is not None and getattr(obj, "layers", None) is not None:
            return obj
    raise AttributeError(
        f"cannot locate decoder root on {type(model).__name__}; "
        "add its layout to tkv.calibration._model_layout"
    )


def decoder_layers(model):
    """Resolve the decoder layer stack (see :func:`decoder_root`)."""
    return decoder_root(model).layers
