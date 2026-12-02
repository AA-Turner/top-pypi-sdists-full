"""Raw mode's step in the dataset link: pick the pair's check and run it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from .classes import link_dataset_classes
from .declaration import declares_raw_mode
from .fitted_model import LinkUser, load_beside, load_or_refuse, require_fitted_weights
from .pairs import RAW_MODE_CHECKED, SURVIVAL, TORCH_SERIES, TORCH_TABULAR
from .schema import dataset_columns
from .sklearn_check import check_raw_model


class RawModeCheck(NamedTuple):
    """``raw_mode_input_contract``'s answer: the checked input contract (to
    print with the class order) and the fitted model it was checked on."""

    #: The checked input contract as text.
    contract: str
    #: The fitted model unpickled from the weights (the model that runs), or
    #: ``None`` when the pair's check loads none (the PyTorch pairs).
    fitted: object = None



def raw_mode_input_contract(
    user: LinkUser, dataset_id: str, content: Mapping[str, Any]
) -> RawModeCheck | None:
    """``User.__check_model``'s raw-mode step, on a passed link answer.

    ``None`` when the model does not declare raw mode, or its task is not one
    the engine runs raw; otherwise a :class:`RawModeCheck`: the checked input
    contract and the fitted model it loaded, which is what runs, so the link's
    federated-averageability gate judges it, not the ``MyModel()`` factory
    (backend#5679, #872). Raises :class:`RawModeCheckError` with a named reason.
    """
    if not declares_raw_mode(user._User__model_file_path):
        return None
    pair = (user._User__category, user._User__framework)
    if pair not in RAW_MODE_CHECKED:
        return None
    if pair in TORCH_TABULAR or pair in TORCH_SERIES:
        from .torch_checks import torch_input_contract

        return RawModeCheck(torch_input_contract(user, dataset_id, content))
    if pair in SURVIVAL:
        from .survival import survival_input_contract

        return RawModeCheck(*survival_input_contract(user, dataset_id))
    weights_path = require_fitted_weights(user)
    model = load_or_refuse(load_beside(user._User__model_file_path), weights_path)
    contract = check_raw_model(
        model,
        columns=dataset_columns(user._User__client, dataset_id),
        category=pair[0],
        dataset_classes=link_dataset_classes(content),
    )
    return RawModeCheck(contract, model)

