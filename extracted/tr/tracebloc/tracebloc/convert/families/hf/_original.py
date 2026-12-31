"""The checkpoint as transformers alone loads it, for the output comparison.

The class is the task's, as the package's is, so the two have the same head and
return the same layers. Its config is the folder's own file, not the one the
package inlines: a setting, a tensor or a forward the conversion got wrong shows
as another output.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from tracebloc.convert.families.hf._build import backbone_renames, checkpoint_keys
from tracebloc.convert.families.hf._build import quiet, with_pad_token_id
from tracebloc.convert.interfaces import GeneratedPackage
from tracebloc.utils.constants import TaskCategory

#: The tasks for which an encoder-decoder (BART, T5) reads more than the check's
#: random token ids: its classifiers an ``<eos>`` token, its bare model decoder ids.
NEEDS_MORE_THAN_IDS = frozenset(
    {
        TaskCategory.EMBEDDINGS,
        TaskCategory.TEXT_CLASSIFICATION,
        TaskCategory.SENTENCE_PAIR_CLASSIFICATION,
        TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION,
        TaskCategory.TEXT_REGRESSION,
    }
)


def original_model(
    state: Mapping[str, Any], auto_class: str, package: GeneratedPackage
) -> Any:
    """The folder loaded into ``auto_class``, for the package's class count.

    ``None`` when there is no output to compare: a folder without weights, or a
    model the check's token ids alone do not run.
    """
    import torch
    import transformers

    if not state["weights"]:
        return None
    folder, category = state["folder"], package.header["category"].value
    classes = package.header.get("output_classes")
    labels = {} if classes is None else {"num_labels": classes.value}
    # Not AutoConfig: config.json may name no model_type, only its architectures.
    config_class = transformers.CONFIG_MAPPING[state["model_type"]]
    # transformers leaves from_pretrained untyped.
    read = config_class.from_pretrained(folder, local_files_only=True, **labels)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    config = cast(Any, read)
    # An encoder saved alone (T5EncoderModel) may keep the full model's config.
    both_halves = config.is_encoder_decoder and auto_class != "AutoModelForTextEncoding"
    if both_halves and category in NEEDS_MORE_THAN_IDS:
        return None
    task_model = getattr(transformers, auto_class)
    # torch leaves fork_rng's devices and manual_seed's seed untyped.
    with quiet(), torch.random.fork_rng(devices=[]):  # pyright: ignore[reportUnknownMemberType]
        renames = backbone_renames(task_model, config, checkpoint_keys(Path(folder)))
        torch.manual_seed(0)  # pyright: ignore[reportUnknownMemberType] - the fresh head's, as in load
        model = task_model.from_pretrained(
            folder,
            config=config,
            dtype=torch.float32,
            local_files_only=True,
            trust_remote_code=False,
            weights_only=True,
            ignore_mismatched_sizes=True,
            key_mapping=renames,
        )
    padded = with_pad_token_id(config.to_dict(), model, package.tokenizer)
    model.config.pad_token_id = padded.get("pad_token_id")
    return model
