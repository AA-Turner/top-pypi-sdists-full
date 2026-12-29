from __future__ import annotations

import gc
import logging
import shutil
import sys
import json
import time
from typing import IO, TYPE_CHECKING, Any

from termcolor import colored
from tqdm import tqdm

from tracebloc.api.responses import with_session_hint
from tracebloc.api.retry_after import busy_message, is_busy_503
from tracebloc.client import TraceblocClient
from tracebloc.console.logger import say
from tracebloc.exceptions import APIError, ModelValidationError, UnsupportedModelTypeError
from tracebloc.compat.frameworks import missing_extra_hint
from tracebloc.convert.gate import ConversionOutcome, upload_file_for
from tracebloc.raw_mode.frame_recording import raw_upload_failure
from tracebloc.utils.errors import format_exception, print_error
from tracebloc.utils.data_probes import validate_kwargs
from tracebloc.utils.model_params import get_model_params_count
from tracebloc.utils.model_loading import (
    remove_tmp_file,
    load_model,
)
from tracebloc.upload.weights_parts import WeightsUploadError, attach_weights
from tracebloc.upload.loss_config import LossConfigMixin
from tracebloc.upload.weights_averaging import WeightsAveragingMixin
from tracebloc.upload.weights_check import (
    WeightsCheckMixin,
    check_weights_without_upload,
)
from tracebloc.utils.constants import (
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    MODEL_PARAMS_LIMIT,
    TRAINED_WEIGHTS_FILENAME,
)

# Timeout for the /check-model/ upload call. The server runs a
# functional test on the uploaded model, which can legitimately take
# longer than the client's default 30s — especially for large models
# or when the backend is under load. 5 minutes gives comfortable
# headroom while still catching a genuinely hung server.
_UPLOAD_MODEL_TIMEOUT_SECONDS = 300

#: The one status that says the backend never saw the request: 503 means no upstream
#: was available, so nothing was forwarded. ``check-model/`` is re-sent on it, twice,
#: after these waits. 502 and 504 are not here: a proxy can answer them after it forwarded
#: the upload (its read timeout expired while the functional test ran, or the upstream
#: died mid-request), so a re-send could store the model twice.
_GATEWAY_STATUSES = frozenset({503})
_GATEWAY_RETRY_WAITS = (2.0, 5.0)

# Indirection so tests can run the waits without sleeping.
_sleep = time.sleep


def _is_bare_gateway_error(response: Any) -> bool:
    """A 503 whose body is empty or the gateway's own HTML page.

    The gateway had no upstream to forward to, so the request never reached the
    backend and re-sending cannot persist the model twice. Any application body (JSON, or
    any text that is not an HTML page) means the backend answered: not retried. Nor is a
    503 with ``Retry-After``, which the client has already waited out.
    """
    if response.status_code not in _GATEWAY_STATUSES or is_busy_503(response):
        return False
    body = (response.content or b"").lstrip()
    return not body or body[:512].lower().startswith((b"<html", b"<!doctype html"))


def _post_check_model(
    client: TraceblocClient, files: dict[str, Any], values: dict[str, Any]
) -> Any:
    """POST ``check-model/``; re-send it on a bare gateway 503, rewinding every file.
    The client re-sends it on a 503 with ``Retry-After``, which the backend answers
    before it stores the model."""
    waits = iter(_GATEWAY_RETRY_WAITS)
    while True:
        response = client.post(
            "check-model/",
            files=files,
            data=values,
            raise_on_error=False,
            timeout=_UPLOAD_MODEL_TIMEOUT_SECONDS,
            retry_on_busy_503=True,
        )
        wait = next(waits, None)
        if wait is None or not _is_bare_gateway_error(response):
            return response
        _sleep(wait)
        for handle in files.values():
            handle.seek(0)


#: What the upload request can raise: a file that will not open, the weights
#: check, the parts upload, the platform's error, an answer that is not the
#: JSON object expected.
_UPLOAD_ERRORS = (
    OSError, ModelValidationError, WeightsUploadError, APIError, ValueError, KeyError, TypeError
)


class Model(WeightsCheckMixin, WeightsAveragingMixin, LossConfigMixin):
    """The upload template every handler subclasses.

    The weights check, the averaging round-trip and the loss selection live
    in the three mixins (RFC-0348 D.4); this class keeps the upload flow.
    """

    # The gate's ConversionOutcome for the file; None sends it as given (Layer 0).
    conversion: ConversionOutcome | None = None

    if TYPE_CHECKING:  # provided by the framework checks mixin each handler composes

        def is_model_supported(self) -> None: ...

        def small_training_loop(self, weight_filename: str, custom_loss: bool = False) -> None: ...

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
        self.model_check_class: Any = None
        self.progress_bar_2: Any = None
        self.model: Any = None
        # Temp dir holding the SafeTensors file re-emitted by
        # ``check_weights`` for upload; removed after the upload attempt.
        self._safetensors_emit_dir: str | None = None
        # The weights read as bfloat16, which the re-emit keeps (the engine reads them).
        self._bf16_keys: frozenset[str] = frozenset()

    def uploaded_params(self) -> tuple[str, str, str, str, Any] | None:
        if self.received_model_name is not None:
            return (
                self.received_model_name,
                self.model_name,
                self.__model_path,
                self.framework,
                self.classes,
            )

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
        """Close the upload handles, then drop the re-emitted SafeTensors dir."""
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
        # Drop the re-emitted SafeTensors temp dir (handles above are
        # closed first — required for rmtree on Windows).
        emit_dir = getattr(self, "_safetensors_emit_dir", None)
        if emit_dir is not None:
            shutil.rmtree(emit_dir, ignore_errors=True)
            self._safetensors_emit_dir = None

    # ------------------------------------------------------------------
    # model_func_checks — template method (#267, WS-U step 0)
    #
    # The eligible/message/progress_bar scaffold below was duplicated
    # across every upload modeler (16 of the 22 bodies AST-identical, in
    # three per-framework clusters). It now lives here once; the steps
    # that genuinely differ hang off three hooks:
    #
    #   _structure_checks()         — pre-training structural validation
    #   _post_training_checks()     — post-fit validation (default no-op)
    #   _stage_pretrained_weights() — ensure a pretrained-weights file
    #                                 exists for the averaging round-trip
    #
    # The per-framework variants of _structure_checks and
    # _stage_pretrained_weights (upload/weights_averaging.py) are dispatched
    # on ``self.framework`` rather than overridden per modeler: the checks mixins
    # (TorchChecks & co.) come AFTER Model in every modeler's MRO, so a
    # mixin-defined hook could never override a Model-defined default.
    # The planned family bases (WS-U steps 1-2) are the right future
    # home for these variants.
    # ------------------------------------------------------------------

    # Success message for the golden result tuple. The time-series
    # modelers historically say "all checks passed" (plural) and their
    # tests + user-facing output pin that, so it is a class attribute
    # rather than a literal in the template.
    _success_message = "all check passed"

    def run_training_step(self) -> tuple[str, Exception] | None:
        """Run the local training step: ``None`` if it passed, else
        ``(phase, error)`` -- phase ``"training"`` (structure checks, smoke
        loop, post-training checks), ``"weights"`` (loading the user's weights
        file onto the model), ``"averaging"`` (the weights round-trip), or
        ``"model_type"`` for any ``UnsupportedModelTypeError``. Callers go
        through ``raw_upload_failure``, which decides whether it runs at all."""
        phase = "training"
        try:
            self._structure_checks()
            self.small_training_loop(TRAINED_WEIGHTS_FILENAME)
            self._post_training_checks()
            phase = "weights" if getattr(self, "weights", False) else "averaging"
            self._stage_pretrained_weights()
            phase = "averaging"
            self.average_weights()
            self.load_averaged_weights()
        except UnsupportedModelTypeError as e:
            return "model_type", e
        except Exception as e:  # noqa: BLE001 - trains the user's model; its error is the answer
            return phase, e
        return None

    def model_func_checks(self) -> tuple[bool, str, str | None, Any]:
        """Validate the model end-to-end for upload.

        Golden tuple contract (pinned by the characterization corpus):
        returns ``(eligible, message, model_name, progress_bar)`` —
        ``model_name`` is ``None`` when any step fails.
        """
        failure = raw_upload_failure(self)
        if failure is not None:
            self.message = f"\nModel checks failed with error:\n {format_exception(failure[1])}{missing_extra_hint(failure[1])}"
            return False, self.message, None, self.progress_bar
        self.message = self._success_message
        return True, self.message, self.model_name, self.progress_bar

    def _structure_checks(self) -> None:
        """Structural validation before the smoke training loop runs.

        Every framework starts with ``is_model_supported`` (provided by
        the framework checks mixin).
        """
        self.is_model_supported()

    def _post_training_checks(self) -> None:
        """Validation that needs the fitted model — default: nothing.

        LifelinesTimeToEvent overrides this to verify the fitted model
        exposes a prediction method (some lifelines methods only exist
        post-fit).
        """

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
