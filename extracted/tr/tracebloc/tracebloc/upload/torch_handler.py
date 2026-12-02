"""Shared constructor for the PyTorch upload handlers that take the plain
``Model`` + ``TorchChecks`` keyword set (tabular, time-to-event, image
classification, semantic segmentation).

Registry dispatch and backend's checker fork reference the concrete
subclass module paths, so every subclass keeps its module and class name;
only the ``__init__`` chain lives here.
"""

from typing import Any

from tracebloc.client import TraceblocClient
from tracebloc.upload.model_upload import Model
from tracebloc.upload.torch_smoke_loop import TorchSmokeLoop
from tracebloc.utils.device import define_device
from tracebloc.validation.pytorch_checks import TorchChecks


class TorchUploadHandler(TorchSmokeLoop, Model, TorchChecks):
    """``Model`` then ``TorchChecks`` initialisation for a PyTorch handler,
    on the shared ``small_training_loop`` template.

    ``_picks_device`` is set by the handlers whose smoke train reads
    ``self.device``; ``define_device`` sets torch's thread count, so the
    others must not call it.
    """

    _picks_device = False

    def __init__(
        self,
        model_name: str,
        client: TraceblocClient,
        weights: bool,
        model_path: str,
        tmp_model_file_path: str,
        tmp_dir_path: str,
        progress_bar_1: Any,
        classes: Any,
        weights_path: str,
        model: Any,
        category: str,
        progress_bar: Any,
        message: str,
        framework: str,
        data_shape: Any,
        batch_size: int,
        model_type: str,
        num_feature_points: Any,
    ) -> None:
        super().__init__(
            model_name=model_name,
            client=client,
            weights=weights,
            model_path=model_path,
            tmp_model_file_path=tmp_model_file_path,
            tmp_dir_path=tmp_dir_path,
            progress_bar_1=progress_bar_1,
            classes=classes,
            weights_path=weights_path,
            framework=framework,
            data_shape=data_shape,
            batch_size=batch_size,
            model_type=model_type,
            num_feature_points=num_feature_points,
        )
        TorchChecks.__init__(
            self,
            model=model,
            category=category,
            progress_bar=progress_bar,
            message=message,
            classes=classes,
        )
        self.__weights_path = weights_path
        self.tmp_file_path = ""
        if self._picks_device:
            self.device = define_device()
        self.loss = None
