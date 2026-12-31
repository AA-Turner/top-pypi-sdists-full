"""``User.link_model_dataset`` and the link request it sends (RFC-0348 D.5).

Composed by :class:`tracebloc.user.User`. The attributes are User's own,
so they are spelt with User's mangled prefix (``self._User__x``): the
names every other module reads stay the same."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, cast

from tracebloc.linking.response import (
    _apply_link_success,  # pyright: ignore[reportPrivateUsage]
    _map_link_response,  # pyright: ignore[reportPrivateUsage]
    # moved to linking.response (#296); re-exported because tests import it from here
    _parse_api_message as _parse_api_message,  # pyright: ignore[reportPrivateUsage]
    regenerated_for_link,
)
from tracebloc.linking.check_model import (
    link_request,
    post_link_check,
    raise_link_failure,
)
from tracebloc.console.logger import say
from tracebloc.api.responses import REUPLOAD_HINT
from tracebloc.exceptions import DatasetLinkingError
from tracebloc.raw_mode.link_check import raw_mode_input_contract
from tracebloc.linking.stored import (
    STORED_MODEL_HINT,
    Fetcher,
    Reference,
    fetch_stored_model,
    library_pick,
    raise_library_refusal,
    stored_model_identity,
)
from tracebloc.linking.library import LibraryRef
from tracebloc.linking.model_dataset import LinkModelDataset
from tracebloc.utils.errors import require_login

if TYPE_CHECKING:
    from tracebloc.client import TraceblocClient
    from tracebloc.config import TraceblocConfig
    from tracebloc.convert.gate import ConversionOutcome


@contextmanager
def _state_restored_on_error(user: object) -> Generator[None]:
    """Put ``user``'s attributes back as they were when the block raises.

    Checking a stored model writes its values over the uploaded model's, one
    attribute at a time: an upload is linkable again only with all of its own."""
    before = dict(vars(user))
    try:
        yield
    except BaseException:
        vars(user).clear()
        vars(user).update(before)
        raise


class UserLinkMethods:
    """Link half of the :class:`tracebloc.user.User` facade."""

    # User's state this half reads and writes, under its mangled names, which
    # no assignment in user.py declares to a type checker. Annotations only.
    _User__batch_size: Any
    _User__category: str
    _User__class_names: object
    _User__class_order: object
    _User__classes: Any
    _User__client: "TraceblocClient"
    _User__config: "TraceblocConfig"
    _User__conversion: "ConversionOutcome | None"
    _User__data_shape: Any
    _User__ext: str
    _User__feature_modification: object
    _User__features: dict[str, Any]
    _User__forecast_horizon: Any
    _User__framework: str
    _User__image_attributes: object
    _User__loss: Any
    _User__model: Any
    _User__model_id: str | None
    _User__model_id_llm: Any
    _User__model_name: str
    _User__model_path: str
    _User__model_type: str
    _User__num_classes: object
    _User__num_feature_points: Any
    _User__resources: object
    _User__sequence_length: Any
    _User__stage: Any
    _User__table_name: object
    _User__tokenizer_id: Any
    _User__total_dataset_size: object
    _User__total_images: object
    _User__utilisation_category: Any
    _User__weights: Any

    if TYPE_CHECKING:  # defined by UserUploadMethods, which User composes first

        def _User__validate_model_file(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
            self,
            model_name: str,
            weights: bool,
            tokenizer: str | None,
            upload: bool,
            conversion: "ConversionOutcome | None" = None,
        ) -> None: ...

    @require_login
    def link_model_dataset(
        self,
        dataset_id: str,
        *,
        model: str | None = None,
        template: str | None = None,
        library_model_id: LibraryRef | None = None,
        library_version: int | None = None,
        weights_file_id: LibraryRef | None = None,
        directory: str | None = None,
    ) -> LinkModelDataset:
        """Link a model to the given dataset and return a training plan.

        With no keyword: the model :meth:`upload_model` last uploaded. With
        ``model`` (the name a model was checked under in the Run drawer, as for
        :meth:`fetch_model`; your own, while live), ``template`` (a ready-made model
        checked there for this dataset) or ``library_model_id`` +
        ``library_version`` [+ ``weights_file_id``] (as :meth:`fetch_library_model`:
        the model and weights file by their library key, or numeric id),
        the model the backend already stores: fetched into ``directory`` (a new
        temporary one when omitted), checked locally as :meth:`upload_model`
        checks it, and linked by reference. See ``tracebloc.linking.stored``.
        If that link fails, the model uploaded before it is still the one a call
        with no keyword links.

        Raises:
            DatasetLinkingError: No model to link (none uploaded, or two of
                ``model``, ``template``, ``library_model_id``), the dataset key
                is invalid, the stored model or library entry is not one you
                can use or fails its checks, the model is incompatible with the
                dataset, or the API returned an unexpected response.
                Transport/HTTP errors are wrapped; the underlying ``APIError``
                is accessible via ``exc.__cause__``.
            ModelValidationError: A fetched model failed its local checks.

        Note:
            If the user is not logged in, the ``@require_login`` decorator
            currently returns ``None`` silently. That behavior is out of
            scope for this change and will be addressed separately.
        """
        library = library_pick(library_model_id, library_version, weights_file_id)
        if model is not None or template is not None or library is not None:
            with _state_restored_on_error(self):
                stored = self._User__prepare_stored_model(
                    dataset_id, model, template, directory, library
                )
                self._User__check_model(dataset_id, stored=stored)
                return self._training_plan(dataset_id)
        if self._User__model_id == "" or self._User__model_id is None:
            raise DatasetLinkingError(
                "Model not uploaded. Please upload a model first."
            )
        self._User__check_model(dataset_id)
        return self._training_plan(dataset_id)

    def _training_plan(self, dataset_id: str) -> LinkModelDataset:
        """The training plan for the linked model and dataset."""
        return LinkModelDataset(
            model_id_llm=self._User__model_id_llm,
            model_id=self._User__model_id,
            tokenizer_id=self._User__tokenizer_id,
            model=self._User__model,
            model_name=self._User__model_name,
            dataset_id=dataset_id,
            client=self._User__client,
            weights=self._User__weights,
            total_dataset_size=self._User__total_dataset_size,
            total_images=self._User__total_images,
            num_classes=self._User__num_classes,
            class_names=self._User__class_names,
            data_shape=self._User__data_shape,
            num_feature_points=self._User__num_feature_points,
            batch_size=self._User__batch_size,
            max_batch_size=getattr(self, "_User__max_batch_size", None),
            model_path=self._User__model_path,
            # LinkModelDataset still spells this keyword ``environment`` — its
            # internal plumbing carries the stage *value* and is deliberately
            # left un-renamed here (kept working per D3); only the public
            # ``User`` surface moves to ``stage``.
            environment=self._User__stage,
            framework=self._User__framework,
            model_type=self._User__model_type,
            category=self._User__category,
            loss=self._User__loss,
            utilisation_category=self._User__utilisation_category,
            feature_modification=self._User__feature_modification,
            table_name=self._User__table_name,
            sequence_length=self._User__sequence_length,
            forecast_horizon=self._User__forecast_horizon,
            resources=self._User__resources,
            image_attributes=self._User__image_attributes,
            class_order=self._User__class_order,
            conversion=self._User__conversion,
        )

    def _User__prepare_stored_model(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        self,
        dataset_id: str,
        model: str | None,
        template: str | None,
        directory: str | None,
        library: Reference | None,
    ) -> Reference:
        """Fetch a stored model and run upload_model's checks, without the upload."""
        stem, paths, reference = fetch_stored_model(
            cast("Fetcher", self), dataset_id, model, template, directory, library
        )
        weights = paths.get("weights") is not None
        self._User__validate_model_file(
            stem, weights, paths.get("tokenizer"), upload=False
        )
        return reference

    def _User__link_answer(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        self, dataset_id: str, stored: Reference | None
    ) -> dict[str, Any]:
        """The check-model answer for the uploaded (or ``stored``) model, mapped by
        ``_map_link_response``; a network failure is a :class:`DatasetLinkingError`."""
        response = post_link_check(
            self._User__client,
            link_request(
                dataset_id,
                stored,
                model_id=self._User__model_id,
                ext=self._User__ext,
                framework=self._User__framework,
                category=self._User__category,
                classes=self._User__classes,
                features=self._User__features,
            ),
            self._User__config.api_base_url,
        )
        raise_library_refusal(response, stored)
        hint = STORED_MODEL_HINT if stored else REUPLOAD_HINT
        return _map_link_response(response, dataset_id, load_failed_hint=hint)

    def _User__relink_regenerated(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        self, dataset_id: str, outcome: "ConversionOutcome", changed: str
    ) -> dict[str, Any]:
        """Check and upload the package regenerated for the dataset, then link it again."""
        say(
            f"'{self._User__model_name}' regenerated for dataset '{dataset_id}': "
            f"{changed}."
        )
        written = outcome.written
        assert written is not None, "a regenerated package is written"
        tokenizer = written.tokenizer
        self._User__validate_model_file(
            outcome.model_name,
            written.weights is not None,
            str(tokenizer) if tokenizer else None,
            upload=True,
            conversion=outcome,
        )
        return self._User__link_answer(dataset_id, None)

    def _User__check_model(  # noqa: N802 — User's mangled name, kept (RFC-0348 D.5)
        self, dataset_id: str, stored: Reference | None = None
    ) -> None:
        """Verify model/dataset compatibility with the tracebloc API.

        On success: populates instance attributes and returns ``None``.
        On any failure: raises :class:`DatasetLinkingError`. For transport
        or HTTP failures, the original :class:`APIError` is chained via
        ``raise ... from api_error`` and available on ``exc.__cause__``.
        Thin orchestrator since #296: response→error mapping, diagnostics
        rendering, and success-state computation live in
        ``tracebloc/linking/response.py``. ``raise_on_error=False`` lets
        ``_map_link_response`` map specific status codes (400/403/409/204)
        to distinct messages; network errors still surface as APIError(0).
        """
        content = self._User__link_answer(dataset_id, stored)
        regenerated = None
        if not stored:
            regenerated = regenerated_for_link(
                self._User__conversion,
                content,
                category=self._User__category,
                features=self._User__features,
            )
        if regenerated is not None:  # RFC-0309 U-D4: one link call for the peer
            content = self._User__relink_regenerated(dataset_id, *regenerated)
        status = content.get("status")

        if status == "failed":
            raise_link_failure(
                content,
                dataset_id,
                category=self._User__category,
                features=self._User__features,
                model_name=self._User__model_name,
            )

        if status == "passed":
            if stored:  # the experiment starts with the stored model's name
                self._User__model_id, self._User__ext = stored_model_identity(content)
            raw = raw_mode_input_contract(self, dataset_id, content)
            state = _apply_link_success(
                content,
                dataset_id,
                category=self._User__category,
                classes=self._User__classes,
                model=raw.fitted
                if raw and raw.fitted is not None
                else self._User__model,
                framework=self._User__framework,
                model_name=self._User__model_name,
                data_shape=self._User__data_shape,
                input_contract=raw.contract if raw else None,
            )
            self._User__total_images = state.total_images
            self._User__num_classes = state.num_classes
            self._User__class_names = state.class_names
            self._User__total_dataset_size = state.total_dataset_size
            self._User__feature_modification = state.feature_modification
            self._User__table_name = state.table_name
            self._User__resources = state.resources
            self._User__image_attributes = state.image_attributes
            self._User__class_order = state.class_order
            return

        raise DatasetLinkingError(
            f"Error Occurred. Linking Failed! (unknown status: {status!r})"
        )
