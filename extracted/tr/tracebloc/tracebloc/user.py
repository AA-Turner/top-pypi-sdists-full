import getpass
import logging
from collections.abc import Callable
from typing import Any, cast

from .compat.deprecation import UNSET, resolve_renamed_kwarg
from .linking.response import (
    # moved to linking.response (#296); re-exported because tests import it from here
    _parse_api_message as _parse_api_message,  # pyright: ignore[reportPrivateUsage]
)
from .api.experiment_status import experiment_status
from .client import TraceblocClient
from .console.logger import say, show_rich
from .config import RetiredStageError, TraceblocConfig
from .auth.env_login import TOKEN_ENV_VAR, read_environment_login
from .auth.two_factor import code_source
from .exceptions import AuthenticationError
from .fetch import fetch_model, fetch_zoo_template
from .inference import user_run_inference  # pyright: ignore[reportUnknownVariableType] - see run_inference
from .linking.library import user_fetch_library_model
from .downloads.seed_weights import fetch_seed_weights
from .utils.errors import require_login
from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    IMAGE_CLASSIFICATION,
)

from .linking.user_methods import UserLinkMethods
from .linking.upload_methods import UserUploadMethods


class User(UserUploadMethods, UserLinkMethods):
    """
    Parameters: username, password

    ***
    Please provide a valid username and password
    Call getToken method on Login to get new token for provided
    username and password
    """

    def __init__(
        self, stage: str | object = UNSET, username: str | None = None,
        password: str | None = None, *, environment: str | object = UNSET,
        account: str | int | None = None,
        two_factor_code: "str | Callable[[], str] | None" = None,
    ) -> None:
        """Open an authenticated tracebloc session.

        Args:
            stage: Which tracebloc deployment to talk to — one of
                ``"local"``, ``"stg"``/``"staging"``,
                ``"prod"``/``"production"``, or ``""`` (production). The
                names come from the backend's stage contract
                (``TraceblocConfig``); the retired ``"dev"`` raises
                ``RetiredStageError``. Onboarding-only; defaults to production.
            username: Account email. Prompted for if omitted, unless a
                ``TRACEBLOC_TOKEN`` in the environment supersedes the prompt.
            password: Account password. Prompted for if omitted.
            environment: Deprecated alias for ``stage`` (renamed in the
                SDK-wide naming pass). Still accepted:
                passing it emits a ``DeprecationWarning`` and its value is
                used as ``stage``. If both are given, ``stage`` wins. The
                accepted values are unchanged. Removed in 8.0.0.
            account: The account to work in, your Personal or one of your
                organisations, named by its account key (12 characters). Its
                number, the account id ``tracebloc account list`` shows, still
                works but is deprecated: the backend will stop taking it. It
                wins over the account the tracebloc CLI works in; with neither,
                your default account applies. Neither a key nor a positive id:
                ``ValueError``, before anything is asked for.
            two_factor_code: With two-factor authentication on: the 6-digit
                code from the authenticator app, a recovery code, or a callable
                returning one per try. Omitted, it is asked for where someone can
                type it, else sign-in raises ``TwoFactorRequiredError``.
        """
        stage = resolve_renamed_kwarg(
            new_name="stage",
            new_value=stage,
            old_name="environment",
            old_value=environment,
            default="production",
        )
        self.__classes = None
        self.__model_upload_params = None
        self.__stage = stage
        try:
            self.__config = TraceblocConfig.for_environment(cast(str, stage))
        except RetiredStageError:
            raise  # its own message says what to use instead
        except ValueError:
            # ``stage`` is onboarding-only, so the message names no stage, and
            # ``from None`` drops the config error that lists them.
            raise ValueError(
                "Could not initialize tracebloc with the provided "
                "configuration. Please follow your tracebloc setup "
                "instructions."
            ) from None
        # TRACEBLOC_API_URL, when the deployment sets it, replaces the URL
        # this stage name maps to; the name itself is untouched and
        # still travels to LinkModelDataset below. See tracebloc.auth.env_login.
        self.__env_login = read_environment_login()
        self.__config = self.__env_login.apply_to(self.__config)
        if self.__env_login.api_host is not None:
            # Say where we are pointed before anything is typed. A poisoned
            # TRACEBLOC_API_URL redirects a typed PASSWORD, not just the
            # token (same class as PIP_INDEX_URL, and accepted as such) —
            # showing the host, as a warning a quieted SDK still shows, is
            # what gives a human at a shell the chance to notice.
            say(f"API: {self.__env_login.api_host}", level=logging.WARNING)
        # Keep self.__url populated for backwards compatibility — the
        # Model class and LinkModelDataset still read it until
        # SDK.1-upload and SDK.1-link migrate them.
        self.__url = self.__config.api_base_url
        self.__client = TraceblocClient(self.__config, account=account)
        self.__username = username
        self.__password = password
        self.__two_factor_code = two_factor_code
        self.__prompted = self._ask_for_missing_credentials()
        self.__token = self.login()
        self._init_model_state()

    def _ask_for_missing_credentials(self) -> bool:
        """Prompt for whichever of email and password the caller left out, and
        say whether anything was asked. With a token in the environment there
        is nothing to ask for. Either way ``login()`` does the authenticating:
        it is the one place that does."""
        if self.__env_login.supersedes_prompt(self.__username, self.__password):
            return False
        prompted = not (self.__username and self.__password)
        if not self.__username:
            self.__username = input("Enter your email address : ")
        if not self.__password:
            self.__password = getpass.getpass("Enter your password : ")
        return prompted

    def _init_model_state(self) -> None:
        """The per-model defaults ``__init__`` sets after login. Split out so
        ``tracebloc.checks.trains`` can resolve a model file exactly the way
        ``upload_model`` does without a session (``_for_local_checks``)."""
        self.__ext = ".py"
        self.__data_shape = 224
        self.__batch_size = 16
        self.__max_batch_size = None  # the model file's, for memory sizing
        self.__model_path = ""
        self.__framework = PYTORCH_FRAMEWORK
        self.__category = IMAGE_CLASSIFICATION
        self.__model_type = ""
        self.__model_id = ""
        self.__tokenizer_id = ""
        self.__model_name = ""
        self.__model_file_path = ""
        self.__weights_file_path = ""
        self.__weights = False
        self.__general_checks_obj = None
        # Declared feature-point count (keypoint / tabular columns / time-series
        # features), captured at upload from general_checks. Threaded into
        # LinkModelDataset so link-time re-validation builds correctly-shaped
        # dummy data. None for categories that don't declare it (NLP / image).
        self.__num_feature_points = None
        self.__model = None
        self.__model_id_llm = None
        self.__loss = None
        self.__message = None
        self.__utilisation_category = "low"
        self.__feature_modification = False
        self.__features = {}
        self.__table_name = ""
        self.__resources = None
        self.__image_attributes = None
        self.__class_order = None
        self.__sequence_length = None
        self.__forecast_horizon = None
        self.__conversion = None  # the converter's outcome for the last upload

    @classmethod
    def _for_local_checks(cls) -> "User":
        """A ``User`` with no session and no client, for the checks that run
        entirely on this machine (``tracebloc.checks``). It can
        resolve and validate a model file (``_prepare_model_check``) but has
        no token, so every ``@require_login`` method refuses on it."""
        user = cls.__new__(cls)
        user.__classes = None
        user.__model_upload_params = None
        user.__stage = None
        user.__client = None
        user.__token = None
        user._init_model_state()
        return user

    def login(self) -> str:
        """Authenticate with the tracebloc API and return an auth token.

        Delegates to :meth:`TraceblocClient.login`, which stores the
        token on the client for subsequent authenticated calls. The
        token is also mirrored onto ``self.__token`` for backwards
        compatibility with code paths that still read it directly
        (e.g. ``Model`` kwargs, ``LinkModelDataset`` kwargs, and the
        ``@require_login`` decorator).

        On an environment-token session there are no credentials to send
        and nothing to send them to, so this re-installs the token from
        ``TRACEBLOC_TOKEN`` instead. It is called from the constructor
        and is safe to call again: the documented quick start is
        ``User()`` followed by ``user.login()``, and re-installing an
        already-installed token costs nothing. Re-installing rather than
        just reporting success is what makes ``logout()`` followed by
        ``login()`` work — after a logout both this object and the
        client hold no token, and a branch that only returned the
        current one would hand back ``None`` while claiming a live
        session, leaving every ``@require_login`` method to no-op.

        A live session that needed a two-factor code is kept rather than signed
        in again, which would need another code. A given code is spent after one
        sign-in, so after ``logout()`` the next one asks for a code where it can.

        Raises:
            AuthenticationError: The credentials were rejected (HTTP 401/403),
                or the two-factor code was (``TwoFactorRequiredError`` when
                none was given and none could be asked for). Credential path
                only — the environment path sends nothing, so an unusable
                ``TRACEBLOC_TOKEN`` instead surfaces as a 401 from the first
                API call that uses it.
            APIError: The API returned a non-2xx response other than 401/403,
                or the request never reached the server (network failure,
                surfaced as ``APIError`` with ``status_code=0``). Credential
                path only, for the same reason.
        """
        if self.__env_login.supersedes_prompt(self.__username, self.__password):
            self.__token = self.__env_login.authenticate(self.__client)
            say(f"\nLogged in with {TOKEN_ENV_VAR} from the environment.")
            return self.__token
        live = self.__client.token
        if self.__client.signed_in_with_two_factor and live is not None:
            # Signing in again would need another code: keep the live session.
            self.__token = live
            say(f"\nLogged in as {self.__username}")
            return live
        # The constructor prompted for whichever of the two the caller left out.
        token = self.__client.login(
            cast(str, self.__username), cast(str, self.__password),
            two_factor_code=code_source(self.__two_factor_code, prompted=self.__prompted),
        )
        if self.__client.signed_in_with_two_factor and isinstance(self.__two_factor_code, str):
            self.__two_factor_code = None  # spent: a later sign-in asks, or says one is needed
        self.__token = token  # keep mirror in sync; see docstring
        say(f"\nLogged in as {self.__username}")
        return token

    @require_login
    def logout(self) -> None:
        """Log out of the current session.

        Delegates to :meth:`TraceblocClient.logout`, which clears the
        client's token even if the server call fails.

        Raises:
            APIError: The API returned a non-200 response, or the request
                never reached the server.
        """
        try:
            self.__client.logout()
        finally:
            # Keep the mirrored token attribute in sync with the client,
            # even if the server call raised.
            self.__token = None
        say("You have been logged out.")

    def _reset_model_state(self) -> None:
        """Reset per-model validation state to its ``__init__`` defaults.

        Called by :meth:`upload_model` before resolving a new model file.
        Re-uploading a second model on the same ``User`` must not carry
        over the previous model's state — most importantly ``__features``,
        which ``__set_model_val_params`` only rewrites for tabular/keypoint
        categories. For image / object detection / segmentation / text
        models it would otherwise keep the prior model's
        ``number_of_columns`` / ``number_of_keypoints`` and corrupt the
        next dataset-link comparison (issue #232).
        """
        self.__features = {}
        self.__data_shape = 224
        self.__model_id = ""
        self.__model_type = ""
        self.__loss = None
        self.__table_name = ""
        self.__sequence_length = None
        self.__forecast_horizon = None
        self.__feature_modification = False
        self.__general_checks_obj = None
        self.__model = None
        self.__conversion = None
        # NLP metadata is populated from ``__general_checks_obj`` during
        # validation (see __set_model_val_params). Reset it too, so a
        # re-upload that fails before validation can't leak the previous
        # model's tokenizer / LLM id / category into a later
        # link_model_dataset comparison (#232 / #805).
        self.__tokenizer_id = ""
        self.__model_id_llm = None
        self.__category = IMAGE_CLASSIFICATION
        # Same reasoning for the declared feature-point count: it is set in
        # __set_model_val_params; clear it here so a re-upload that fails
        # before validation can't leak the previous model's count into
        # link-time dummy-data sizing.
        self.__num_feature_points = None
        self.__max_batch_size = None

    # Quoted: unquoted, the API snapshot reads `typing.Any` on 3.11 and `Any` on 3.14.
    def get_experiment_status(self, experiment_key: str) -> "dict[str, Any] | None":
        """Read a submitted experiment's current status by its key.

        ``start()`` prints an experiment id — that value is the
        ``experiment_key``. Pass it here to check a run's state without
        leaving the SDK (the package is otherwise blind after ``start()``).

        Args:
            experiment_key: The key ``start()`` printed (globally unique).

        Returns:
            A dict describing the run, or ``None`` when no accessible
            experiment exists for the key:

            - ``experiment_key`` (str)
            - ``status`` (int) — raw backend status code
            - ``status_display`` (str) — human label, e.g. ``"Running"`` /
              ``"Completed"`` / ``"Averaging"``
            - ``category`` (str | None) — the failure bucket (``data`` /
              ``resource`` / ``egress`` / ``model`` / ``infra``); ``None``
              until the run has failed
            - ``reason`` (str | None) — failure message, formatted
              ``"<Category>: <reason>"``; ``None`` until the run has failed

            ``None`` means the backend answered 404: the key is unknown, the
            experiment isn't visible yet (just submitted), or it isn't
            accessible to this account — the API answers all three the same
            way, so they can't be told apart here. ``None`` never means "not
            logged in": that raises ``AuthenticationError`` instead, so the
            ``None`` return is unambiguously "no accessible experiment".

        Raises:
            AuthenticationError: No active session — the user is not logged
                in (or has logged out). Raised rather than returned so it is
                never confused with the 404 ``None`` result above.
            APIError: An unexpected non-200/404 response, a malformed /
                non-dict success body, or a network failure (surfaced with
                ``status_code=0``).
        """
        # NB: deliberately not the shared ``@require_login`` decorator — that
        # returns ``None`` when unauthenticated, which would be indistinguishable
        # from this method's meaningful 404 ``None``. Raise instead.
        if not getattr(self, "_User__token", None):
            raise AuthenticationError(
                "You are not logged in. Please go back to "
                "'1. Connect to Tracebloc' and proceed with logging in."
            )
        return experiment_status(self.__client, experiment_key)

    def fetch_model(self, model_name: str, directory: str = ".") -> dict[str, str | None]:
        """Download the model uploaded from the Run drawer into ``directory``.

        Writes ``<model_name>.py`` (or ``.zip``), ``_weights.<ext>`` and ``_tokenizer.json``
        as the upload had them -- the names ``upload_model`` / ``checks.trains`` look for.
        ``model_name`` is the uploaded file's name without ``.py`` / ``.zip``; only this
        account's own upload, for 24 hours. See :func:`tracebloc.fetch.fetch_model`.
        """
        return fetch_model(self.__session_client(), model_name, directory)

    def fetch_zoo_template(
        self, template_id: str, dataset: str, directory: str = "."
    ) -> dict[str, str | None]:
        """The ready-made model picked for ``dataset``, likewise: :func:`tracebloc.fetch.fetch_zoo_template`."""
        return fetch_zoo_template(self.__session_client(), template_id, dataset, directory)

    def fetch_seed_weights(self, template: str, directory: str = ".") -> str:
        """A ready-made model's seed ``<stem>_weights.pkl``: :func:`tracebloc.downloads.seed_weights.fetch_seed_weights`."""
        return fetch_seed_weights(self.__session_client(), template, directory)

    # inference only: tracebloc.inference; its unannotated ``self`` is the bound User
    run_inference = user_run_inference  # pyright: ignore[reportUnknownVariableType]
    fetch_library_model = user_fetch_library_model  # tracebloc.linking.library

    def __session_client(self) -> TraceblocClient:
        if not getattr(self, "_User__token", None):
            raise AuthenticationError("You are not logged in.")
        return self.__client

    def help(self) -> None:
        say(
            "User is a method in this package which authenticates the user, provides access to Tracebloc, "
            "lets you upload your model, set the training plan and more.\n"
        )

        say("Only registered Users are allowed to access this package.\n")

        say("In order to authenticate, run cell.")

        say("Enter email register on tracebloc and password.\n")

        say("Other user attributes are upload_model(), link_model_dataset() and run_inference()\n")

        say("upload_model():")
        say("This helps user to upload a compatible model and weights.\n")

        say("link_model_dataset():")
        say("Link uploaded model with a dataset.\n")

        show_rich(
            "For more information check the [link=https://docs.tracebloc.io/join-use-case/start-training]docs[/link]"
        )
