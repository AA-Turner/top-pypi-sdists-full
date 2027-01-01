from __future__ import annotations

import gc
import logging
import shutil
import sys
import json
from typing import IO, Any

from termcolor import colored
from tqdm import tqdm

from tracebloc.api.responses import with_session_hint
from tracebloc.api.retry_after import busy_message, is_busy_503
from tracebloc.client import TraceblocClient
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError, ModelValidationError
from tracebloc.convert.gate import ConversionOutcome, upload_file_for
from tracebloc.utils.errors import format_exception, print_error
from tracebloc.utils.data_probes import validate_kwargs
from tracebloc.utils.model_params import get_model_params_count
from tracebloc.utils.model_loading import (
    remove_tmp_file,
    load_model,
)
from tracebloc.upload.check_model_request import (
    _post_check_model,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.upload.weights_parts import WeightsUploadError, attach_weights
from tracebloc.upload.loss_config import LossConfigMixin
from tracebloc.upload.training_step import TrainingStepMixin
from tracebloc.upload.weights_check import (
    WeightsCheckMixin,
    check_weights_without_upload,
)
from tracebloc.utils.constants import (
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    MODEL_PARAMS_LIMIT,
)

#: What the upload request can raise: a file that will not open, the weights
#: check, the parts upload, the platform's error, an answer that is not the
#: JSON object expected.
_UPLOAD_ERRORS = (
    OSError, ModelValidationError, WeightsUploadError, APIError, ValueError, KeyError, TypeError
)


class Model(WeightsCheckMixin, TrainingStepMixin, LossConfigMixin):
    """The upload template every handler subclasses.

    The weights check, the local training step (with its averaging round-trip)
    and the loss selection live in the mixins (RFC-0348 D.4); this class keeps
    the upload flow.
    """

    # The gate's ConversionOutcome for the file; None sends it as given (Layer 0).
    conversion: ConversionOutcome | None = None

    def __init__(self, **kwargs: Any) -> None:
        self.message: str | None = None
        validate_kwargs(
            kwargs,
            {
                "weights_path",
                "progress_bar_1",
                "model_path",
                "model_name",
                "classes",
                "client",
                "weights",
                "tmp_model_file_path",
                "tmp_dir_path",
                "framework",
                "data_shape",
                "batch_size",
                "model_type",
                "num_feature_points",
                "tokenizer_path",
                "conversion",
            },
        )
        self.weights_path: str = kwargs["weights_path"]
        self.progress_bar: Any = kwargs["progress_bar_1"]
        self.__model_path: str = kwargs["model_path"]
        self.model_name: str = kwargs["model_name"]
        self.classes: Any = kwargs["classes"]
        # Phase SDK.1-upload: HTTP now goes through TraceblocClient. The
        # client owns the base URL, auth header, and timeout — so we no
        # longer store `token` or `url` here.
        self._client: TraceblocClient = kwargs["client"]
        self.weights: Any = kwargs["weights"]
        self.tmp_model_file_path: str = kwargs["tmp_model_file_path"]
        self.tmp_dir_path: str = kwargs["tmp_dir_path"]
        self.framework: str = kwargs["framework"]
        self.data_shape: Any = kwargs["data_shape"]
        self.batch_size: int = kwargs["batch_size"]
        self.model_type: str = kwargs["model_type"]
        self.num_feature_points: Any = kwargs["num_feature_points"]
        # Optional: a contributor-supplied tokenizer.json uploaded with the
        # model (issue #748). Distributed to clients as a model artifact, so
        # custom-tokenizer federations share one tokenizer by construction —
        # exactly how ``tokenizer_id`` already works for HF tokenizers. Only
        # the text/MLM handlers pass it; every other handler leaves it None.
        self.tokenizer_path: str | None = kwargs.get("tokenizer_path")
        self.conversion: ConversionOutcome | None = kwargs.get("conversion")
        self.average_weights_file_path: str | None = None
        self.received_model_name: str | None = None
        # Captures the most specific reason a recent ``validate_model_file``
        # / ``upload_model`` call failed, so the caller (``User.upload_model``)
        # can surface it instead of the generic "server did not return a
        # model id." When a step succeeds this stays at None. See issue #118.
        self.failure_reason: str | None = None
        # True once the platform has been contacted (weights sent in parts, or
        # the check-model request): a failure before that is the SDK's own
        # refusal and must not be worded as the server's.
        self.request_sent: bool = False
        self.progress_bar_2: Any = None
        self.model: Any = None
        # Temp dir holding the SafeTensors or pickle file re-emitted by
        # ``check_weights`` for upload; removed after the upload attempt.
        self._safetensors_emit_dir: str | None = None
        # The weights read as bfloat16, which the re-emit keeps (the engine reads them).
        self._bf16_keys: frozenset[str] = frozenset()

    def validate_model_file(self, upload: bool = True) -> None:
        # upload=False: every check, then no POST (see _stored_link).
        self.validated = False
        if not self._passes_model_support_check():
            return None
        # The user explicitly opted into pretrained weights — a failed
        # staging must abort, not silently continue from random init.
        if not self.copy_weights_if_enabled():
            remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
            return None
        try:
            (
                status,
                self.message,
                _model_name,
                _progress_bar,
            ) = self.model_func_checks()
            if not status:  # pragma: no cover
                self.failure_reason = (
                    f"model_func_checks rejected the file: {self.message}"
                )
                remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
                print_error(text=self.message)
                self.progress_bar.close()
                return None
            self.model = load_model(
                update_progress_bar=True,
                tmp_model_file_path=self.tmp_model_file_path,
                tmp_dir_path=self.tmp_dir_path,
                message=self.message,
                progress_bar=self.progress_bar,
            )
            remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
            self.progress_bar.close()
            if not upload:
                self.validated = check_weights_without_upload(self)
                return None
            self.received_model_name = self.upload_model()
            self.progress_bar_2.close()
        except FileNotFoundError as e:  # pragma: no cover
            self.failure_reason = (
                f"file not found during upload (last message: {self.message}): {format_exception(e)}"
            )
            print_error(
                text=f"\nUpload failed due to reason {self.message}",
                docs_print=True,
                docs="For more information check the [link=https://docs.tracebloc.io/user-uploadModel]docs[/link]",
            )
            remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
            self.progress_bar.close()
            return None
        # The upload's last stop: it loads and trains the user's model.
        except Exception as e:  # pragma: no cover  # noqa: BLE001
            # Stale ``self.__url`` check (pre-SDK.1) removed — that
            # attribute hasn't existed since HTTP moved to TraceblocClient,
            # and triggering this branch raised AttributeError instead of
            # surfacing ``e``. Always log the exception detail now; the
            # eventual ModelValidationError reads ``self.failure_reason``
            # so this is the only place the user sees the upstream cause.
            # Inside the except block, sys.exc_info() always has a traceback.
            self.failure_reason = (
                f"unexpected error during upload at line "
                f"{sys.exc_info()[-1].tb_lineno} (last message: {self.message}): {format_exception(e)}"  # pyright: ignore[reportOptionalMemberAccess]
            )
            print_error(text=f"\nUpload failed.\n")
            say(
                f"Error in Upload is {format_exception(e)} at {sys.exc_info()[-1].tb_lineno} "  # pyright: ignore[reportOptionalMemberAccess]
                f"with message : {self.message}",
                level=logging.ERROR,
            )
            remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
            self.progress_bar.close()
            return None

    def _passes_model_support_check(self) -> bool | None:
        """The parameter-count pre-check; on failure, clean up and say why."""
        try:
            # check if model has supported parameters
            # Exclude statistical frameworks (sklearn, lifelines, scikit_survival) from parameter checking
            # as they don't have trainable parameters in the neural network sense
            if self.framework not in [SKLEARN_FRAMEWORK, LIFELINES_FRAMEWORK, SCIKIT_SURVIVAL_FRAMEWORK]:
                self.check_model_support()
            gc.collect()
        except Exception as e:  # noqa: BLE001 - counts the user's model's own parameters()
            self.failure_reason = f"model-support pre-check raised: {format_exception(e)}"
            print_error(
                text=f"\nUpload failed due to {format_exception(e)}",
                docs_print=True,
                docs="For more information check the [link=https://docs.tracebloc.io/user-uploadModel]docs["
                "/link]",
            )
            remove_tmp_file(tmp_dir_path=self.tmp_dir_path)
            self.progress_bar.close()
            return None
        return True

    def _mark_request_sent(self) -> None:
        self.request_sent = True

    def upload_model(self) -> str | None:
        model_file = None
        model_weights = None
        tokenizer_file = None
        try:
            self.progress_bar_2 = tqdm(total=1, desc="Model Upload Progress")
            model_file = open(upload_file_for(self.__model_path, self.conversion), "rb")
            files: dict[str, Any] = {"upload_file": model_file}
            values: dict[str, Any] = {
                "model_name": self.model_name,
                "set_weights": bool(self.weights),
                "type": "functional_test",
            }
            if self.weights:
                # Raises ModelValidationError on any weights-load failure.
                self.check_weights()
                model_weights = attach_weights(
                    self._client,
                    self.weights_path,
                    files,
                    values,
                    on_contact=self._mark_request_sent,
                )
            # Attach a contributor-supplied tokenizer.json as a model artifact
            # (issue #748). The backend stores it against the model and ships
            # it to every client with the weights; ``upload_tokenizer`` mirrors
            # the ``upload_file`` / ``upload_weights`` multipart fields.
            tokenizer_path = getattr(self, "tokenizer_path", None)
            if tokenizer_path:
                tokenizer_file = open(tokenizer_path, "rb")
                files["upload_tokenizer"] = tokenizer_file
            # call check-model API to do functional test. The client
            # handles URL resolution, auth header, and raise_on_error.
            self._mark_request_sent()
            r = _post_check_model(self._client, files, values)
            if r.status_code == 202:
                body_unicode = r.content.decode("utf-8")
                content = json.loads(body_unicode)
                text = content["text"]
                check_status = content["check_status"]
                model_name = content["model_name"]
                if not check_status:
                    self.failure_reason = f"server validation rejected the model: {text}"
                    self.refusal = text  # raised by User.upload_model, unprinted
                    return None
            else:
                check_status = False
                text = "error occured while uploading on server"
                model_name = None
                # Truncate long bodies (e.g. HTML 500 pages) to keep the
                # eventual ModelValidationError message readable.
                body_snippet = r.content.decode("utf-8", errors="replace")[:500]
                self.failure_reason = with_session_hint(
                    busy_message(r.status_code) if is_busy_503(r)
                    else f"server returned HTTP {r.status_code}: {body_snippet}",
                    r.status_code,
                )
            if not check_status:
                tex = colored(
                    text,
                    "red",
                )
                say(tex, "\n", level=logging.ERROR)
                return None
            self.progress_bar_2.update(1)
            return model_name
        except _UPLOAD_ERRORS as e:
            self.failure_reason = f"upload request raised: {format_exception(e)}"
            text = colored(
                f"\nUpload failed with message :{format_exception(e)}",
                "red",
            )
            say(text, "\n", level=logging.ERROR)
        finally:
            # Any exit, including errors outside _UPLOAD_ERRORS, ends the bar.
            self.progress_bar_2.close()
            self._release_upload_files(model_file, model_weights, tokenizer_file)

    def _release_upload_files(
        self,
        model_file: IO[bytes] | None,
        model_weights: IO[bytes] | None,
        tokenizer_file: IO[bytes] | None,
    ) -> None:
        """Close the upload handles, then drop the re-emitted weights' dir."""
        # Close every opened upload handle on all paths — including the
        # exception path (e.g. check_weights or _client.post raising) —
        # so a contributor tokenizer / model / weights file isn't leaked
        # until garbage collection. ``close()`` is idempotent.
        for fh in (model_file, model_weights, tokenizer_file):
            if fh is not None:
                try:
                    fh.close()
                except OSError:
                    pass
        # Drop the re-emitted weights' temp dir (handles above are
        # closed first — required for rmtree on Windows).
        emit_dir = getattr(self, "_safetensors_emit_dir", None)
        if emit_dir is not None:
            shutil.rmtree(emit_dir, ignore_errors=True)
            self._safetensors_emit_dir = None

    def check_model_support(self) -> None:
        # get model trainable parameters
        total_params = get_model_params_count(
            framework=self.framework, model=self.model
        )
        if total_params > MODEL_PARAMS_LIMIT:
            # Raised, not printed-and-returned: ``validate_model_file``'s
            # except clause is the single abort path (print + tmp-dir
            # cleanup + progress-bar close). A bare ``return`` here let
            # the upload continue into ``model_func_checks`` with the
            # tmp dir already deleted, failing later with an unrelated
            # error instead of this message.
            raise ModelValidationError(
                f"model has {total_params} trainable parameters — please "
                f"provide a model with fewer than {MODEL_PARAMS_LIMIT}"
            )
