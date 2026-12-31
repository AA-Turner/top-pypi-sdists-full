"""``cmpnd.Client`` — scoped, membership-based tracing.

A ``Client`` traces only the programs run through its ``run_program`` /
``optimize_program`` methods, and carries its own config — tags, credentials,
endpoint — independent of the process-global config that ``cmpnd.configure()`` +
``cmpnd.auto_instrument()`` read. The two are orthogonal: a client never touches
global state, and ``cmpnd.configure()`` never re-tags a client.

    >>> with cmpnd.Client(project_tags=["rag-v1"], api_key="ct_x") as sdk:
    ...     sdk.run_program(program, question="…")
    ...     sdk.optimize_program(program, gepa, trainset=train, valset=val)
    ...     rows = sdk.list_traces(status="error")

The client applies its callback only around each call, through
``dspy.context(callbacks=...)`` — a thread-local override DSPy restores on exit
and propagates to its own eval / parallel threads. It registers nothing global
and holds no OS resource: exporters are pooled by credentials at module scope
(:mod:`cmpnd._exporter_pool`), so a client may fall out of scope with nothing to
release. ``close()`` is an optional alias for end-of-scope flushing.
"""

from __future__ import annotations

import dataclasses
import urllib.parse
from collections.abc import Callable, Iterator, Mapping
from functools import wraps
from typing import Any, Literal, ParamSpec, TypeVar

from . import (
    _account,
    _assessments,
    _deployments,
    _exporter_pool,
    _http,
    _timespec,
    _traces,
    _valsets,
    callback,
    configuration,
    credentials,
    identity,
    kernel_lines,
    program_evals,
    programs,
)
from .deployment_metadata import DeploymentSignatureResponse
from .lm_settings import LMOverrides

_P = ParamSpec("_P")
_R = TypeVar("_R")


def _label_filter_hint(function: Callable[_P, _R]) -> Callable[_P, _R]:
    @wraps(function)
    def checked(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        if "metadata" in kwargs:
            raise TypeError(
                "Client.list_traces() got an unexpected keyword argument 'metadata'. "
                "Did you mean 'labels'? Use labels= to filter label keys."
            )
        return function(*args, **kwargs)

    return checked


def _refuse_program_name_selector(inputs: dict[str, Any], method: str) -> None:
    """Refuse a ``program_name`` among a run's inputs, which the client spells ``entrypoint=``.

    The run body would otherwise move it beside the inputs as the module selector, so
    ``program_name=`` would pick a module without the client's keyword.
    """
    if "program_name" in inputs:
        raise TypeError(f"cmpnd.Client.{method}() takes entrypoint= to choose the module to run, not program_name=.")


def _run_id_of(run: Any) -> str:
    """The ``op_`` id ``run`` names: an id, an ``OptimizeError`` or a ``DeployedProgram``."""
    from . import execution, optimization

    if isinstance(run, optimization.OptimizeError):
        run_id = run.optimization_id
    elif isinstance(run, execution.DeployedProgram):
        run_id = run.optimization_run_id
    else:
        run_id = run
    if not isinstance(run_id, str) or not run_id:
        raise ValueError(f"{run!r} names no optimization run; pass the run's op_ id")
    return run_id


class Client:
    """Scoped, membership-based DSPy/GEPA tracing, orthogonal to auto_instrument."""

    # The extra keywords build a Config, whose program_id only a worker sets, so this refuses a caller's program_id=.
    @identity.refuses_deprecated_program_id(
        "Client(program_id=)", f"run a {identity.PROGRAM_NAME_FORM} through the client."
    )
    def __init__(
        self,
        *,
        project_tags: str | list[str] | None = None,
        api_key: str | None = None,
        endpoint: str | None = None,
        **config_kwargs: Any,
    ) -> None:
        # The same order as the CLI: argument, CMPND_API_KEY, then `cmpnd login`'s key.
        addresses = _account.endpoints(endpoint)
        resolved_key = _account.api_key(api_key, addresses.app)
        if not resolved_key:
            raise ValueError(_account.missing_key_message(addresses.app))
        resolved_tags = configuration._validate_project_tags(project_tags) if project_tags is not None else None
        if "max_queue_bytes" not in config_kwargs:
            env_max_queue_bytes = configuration.max_queue_bytes_from_environment()
            if env_max_queue_bytes is not None:
                config_kwargs["max_queue_bytes"] = env_max_queue_bytes
        if "default_tags" in config_kwargs:
            from . import labels as trace_labels

            tags = trace_labels.validate(config_kwargs["default_tags"], argument="default_tags")
            if any(not isinstance(value, str) for value in tags.values()):
                raise ValueError("default_tags values must be strings. Use labels= for lists of strings.")
            trace_labels.validate({**tags, **config_kwargs.get("labels", {})}, argument="default_tags and labels")
            config_kwargs["default_tags"] = dict(tags)
        self._config = configuration.Config(
            api_key=resolved_key,
            endpoint=addresses.app,
            project_tags=resolved_tags,
            # Resolved as configure() resolves it, from CMPND_PROGRAM_ID.
            program_id=configuration._resolve_program_id(None),
            **config_kwargs,
        )
        configuration.warn_about_sending(self._config.endpoint)
        # One recorder per client, fixed to this config. Every call the client
        # scopes installs this same instance, so its tags and credentials ride
        # into DSPy's eval / parallel threads with it.
        self._callback = callback.CmpndCallback(own_config=self._config)
        self._active = True

    # -- lifecycle --------------------------------------------------------

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def close(self) -> None:
        """Flush for end-of-scope durability and deactivate the client.

        Idempotent, and releases no resource — the exporter is pooled and drains
        at process exit regardless. After this, ``run_program``, ``evaluate`` and
        ``optimize_program`` raise, catching a name used past its scope.
        """
        self._active = False
        _exporter_pool.flush(self._config)

    def _check_active(self) -> None:
        if not self._active:
            raise RuntimeError("client is closed; create a new cmpnd.Client")

    def _scoped_callbacks(self) -> list[Any]:
        """This client's callback, plus the caller's own non-cmpnd callbacks.

        Filter-then-append: strip every other ``CmpndCallback`` so exactly one
        client records a given call, keep the caller's own DSPy callbacks so they
        still fire.
        """
        import dspy

        inherited = [
            cb for cb in (dspy.settings.get("callbacks", []) or []) if not isinstance(cb, callback.CmpndCallback)
        ]
        return [*inherited, self._callback]

    # -- scoped runs ------------------------------------------------------

    @staticmethod
    def _as_program(obj: Any) -> Any:
        """``obj`` when it is a ``cmpnd.Program``, else None."""
        from . import named_programs

        return obj if isinstance(obj, named_programs.Program) else None

    def _require_program(self, program: Any) -> Any:
        """``program`` when it is a ``cmpnd.Program``, else a ``TypeError`` that says how to make one.

        A client runs named programs only. A program's name says where its traces and
        runs go, and its LM is what it runs on.
        """
        named = self._as_program(program)
        if named is None:
            raise TypeError(
                f"cmpnd.Client runs a cmpnd.Program, not a plain {type(program).__name__}: give it a program "
                "name with cmpnd.Program(PROGRAM_NAME, module=..., lm=...), or decorate its class with "
                "@cmpnd.program(PROGRAM_NAME)."
            )
        return named

    def _declared(self, program: Any) -> dict[str, Any]:
        """The ``dspy.context`` settings that run ``program`` under its declared name.

        A ``cmpnd.Program`` runs on its own LM, which an enclosing program's LM would
        override, and declares its name.
        """
        from . import named_programs

        return {
            "lm": program.lm,
            named_programs.PROGRAM_LM_SETTING: program.lm,
            callback.DECLARED_PROGRAM_SETTING: program.name,
        }

    def run_program(self, program: Any, **inputs: Any) -> Any:
        """Run ``program(**inputs)`` traced on this client's account.

        ``program`` is a ``cmpnd.Program``; a plain DSPy module is refused. The program
        runs on its own LM, and its traces go to the program with its name. A program
        adds no span of its own, so a program and its module run plain record the same
        structure.
        """
        self._check_active()
        self._require_program(program)
        import dspy

        with dspy.context(callbacks=self._scoped_callbacks(), **self._declared(program)):
            return program(**inputs)

    def evaluate(self, program: Any, devset: Any, metric: Any, **evaluate_kwargs: Any) -> Any:
        """Evaluate ``program`` on ``devset`` with ``dspy.Evaluate``, traced on this client's account.

        Runs ``dspy.Evaluate(devset=devset, metric=metric, **evaluate_kwargs)(program)``
        and returns what it returns, a ``dspy.evaluate.EvaluationResult``.
        ``evaluate_kwargs`` are ``dspy.Evaluate``'s own, such as ``num_threads`` or
        ``failure_score``.

        ``program`` is a ``cmpnd.Program``; a plain DSPy module is refused. Each example
        runs on the program's LM, its trace goes to the program with its name, and the
        eval run is recorded on that program, including the examples DSPy's worker
        threads run.
        """
        self._check_active()
        self._require_program(program)
        import dspy

        with dspy.context(callbacks=self._scoped_callbacks(), **self._declared(program)):
            return dspy.Evaluate(devset=devset, metric=metric, **evaluate_kwargs)(program)

    def optimize_program(
        self,
        program: Any,
        optimizer: Any,
        *,
        trainset: Any,
        valset: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Optimize ``program`` locally with ``optimizer.compile(...)``, traced on this client's account.

        Scopes the client's callback around the compile, so every rollout the
        optimizer runs traces on this client's account, including the eval-pool
        threads DSPy spawns.

        For a real ``dspy.GEPA``, ``dspy.experimental.ReAnchor`` or
        ``dspy_side_questions.SideQuestions`` it also owns the
        optimization-run record: it
        mints the tracker with the client's tags and publishes it through the
        client's own transport, and — when ``auto_instrument`` is also active —
        suppresses the global class patch so the run is recorded once, on the
        client's account, not the global one.

        ``program`` is a ``cmpnd.Program``; a plain DSPy module is refused. The
        optimizer works on the program's module, on the program's LM, and its rollouts
        and run record go to the program with its name. The result is a copy of the
        program, of the same class and with the same name and LM, holding the optimized
        module. The optimization runs in this process; ``optimize_deployment`` runs one
        on the platform.
        """
        self._check_active()
        named = self._require_program(program)
        import copy

        import dspy

        from . import _proact_tracking, _reanchor_patch, _side_questions_patch, named_programs

        whole = named_programs.runs_itself(named)
        module = program if whole else named.module
        result: Any = None
        with dspy.context(callbacks=self._scoped_callbacks(), **self._declared(program)):
            try:
                if isinstance(optimizer, dspy.GEPA):
                    result = self._run_gepa(
                        optimizer,
                        module,
                        trainset=trainset,
                        valset=valset,
                        kwargs=kwargs,
                        declared_name=named.name,
                    )
                elif _reanchor_patch.is_reanchor(optimizer):
                    result = self._run_owned_optimization(
                        _reanchor_patch._run_tracked_compile,
                        optimizer,
                        module,
                        trainset=trainset,
                        valset=valset,
                        kwargs=kwargs,
                        declared_name=named.name,
                    )
                elif _side_questions_patch.is_side_questions(optimizer):
                    result = self._run_owned_optimization(
                        _side_questions_patch._run_tracked_compile,
                        optimizer,
                        module,
                        trainset=trainset,
                        valset=valset,
                        kwargs=kwargs,
                        declared_name=named.name,
                    )
                elif _proact_tracking.is_proact(optimizer):
                    result = self._run_owned_optimization(
                        _proact_tracking.run_tracked_compile,
                        optimizer,
                        module,
                        trainset=trainset,
                        valset=valset,
                        kwargs=kwargs,
                        declared_name=named.name,
                    )
                else:
                    result = optimizer.compile(module, trainset=trainset, valset=valset, **kwargs)
            finally:
                self._callback._clear_optimization_trace_state()
        if whole and isinstance(result, type(named)):
            # The optimizer worked on the program itself and returned a copy of it, which
            # deep-copied the LM; the copy gets the program's back.
            result.lm = named.lm
            return result
        optimized = copy.copy(named)
        optimized.module = result
        return optimized

    # -- deployments ------------------------------------------------------

    def deploy_program(
        self,
        program: Any,
        *,
        metric: Any = None,
        timeout: float = 300,
        metadata: Any = None,
        provider: credentials.Provider | None = None,
        credential: credentials.Provider | None = None,
        kernel_line: kernel_lines.KernelLine | None = None,
        lm_overrides: LMOverrides | None = None,
        from_candidate: str | None = None,
    ) -> Any:
        """Deploy ``program`` to the platform on this client's account, and return its ``cmpnd.DeployedProgram``.

        ``program`` is a ``cmpnd.Program``; a plain DSPy module is refused. The
        program's module is packaged and deployed under the program's name and on the
        program's LM. The name resolves to its program id, which the platform makes the
        first time your organization uses the name. A predictor with its own LM keeps
        it, and the deployment's model is the LM the packaged source names. On a server
        with no program names, such as self-host release 2026-001, the deployment goes
        without a program id, and the SDK logs a warning.

        Args:
            program: The ``cmpnd.Program`` to deploy.
            metric: Optional metric callable for optimization support.
            timeout: Seconds to wait for the deployment to become ready (default
                300), measured from the moment the upload completes. A transient
                failure while waiting, such as a lost connection, a slow answer or a
                5xx, is retried inside this budget. Packaging, the create call and the
                upload run before that clock starts and have their own per-request
                timeouts.
            metadata: Optional JSON-serializable dict with string keys, within 64
                KiB, stored with the deployment record.
            provider: The provider the program's model spends when it runs hosted,
                from ``client.get_provider(NAME)``. Without one, the deployment
                spends the organization's default provider. The deployment records
                the provider's name, and each call spends the newest key sealed under
                it. A key on the program's LM is never sent: the platform spends only
                sealed keys.
            credential: Deprecated name of ``provider``. It still works and warns.
            kernel_line: The DSPy line the new version runs on, from
                ``get_kernel_line(dspy=MINOR)``, as ``cmpnd deploy --dspy`` names it.
                Omit it to use the platform default, regardless of your local DSPy
                version or the program's default tag.
            lm_overrides: The LM settings the deployment runs with over the program's
                own, such as ``cmpnd.LMOverrides(reasoning_effort="high")``, as
                ``cmpnd deploy --lm-override`` names them. Each one set wins over the
                program's value for that key, and the deployment records both. The
                ready ``DeployedProgram.lm_settings`` shows what it resolved to.
            from_candidate: The optimization candidate the program runs, as
                ``"op_RUN/ca_CANDIDATE"`` from ``list_candidates``. The deployment
                records the run and the candidate, and reads as optimized. The
                platform refuses the upload when an instruction the candidate names
                differs from the program's, and names the first that differs.

        Raises:
            TypeError: If ``program`` is not a ``cmpnd.Program``, ``provider`` is a
                string, or both ``provider`` and ``credential`` are given. Look a
                provider up with ``get_provider``. Also if ``kernel_line`` is not a
                ``KernelLine``, or if ``lm_overrides`` is not a ``cmpnd.LMOverrides``.
            ValueError: If the program overrides ``forward``. Packaging cannot
                rebuild a program's own code yet. Also if the module's class needs
                constructor arguments, because the uploaded program builds it with
                none, and if ``from_candidate`` is not ``"op_RUN/ca_CANDIDATE"``.
            SourceCheckError: If the uploaded program does not import in the
                isolated check ``cmpnd deploy <file>`` runs.
            DeployFailed: If the platform could not make the deployment ready.
            TimeoutError: If the deployment is not ready within ``timeout`` seconds.
        """
        self._check_active()
        self._require_program(program)
        chosen = credentials.chosen(provider, credential, "cmpnd.Client.deploy_program")
        credential_name = credentials.name_of(chosen, "cmpnd.Client.deploy_program(provider=)")
        from . import deployment

        return deployment.deploy_program(
            program,
            self._config,
            metric=metric,
            timeout=timeout,
            metadata=metadata,
            credential_name=credential_name,
            kernel_line=kernel_line,
            lm_overrides=lm_overrides,
            from_candidate=from_candidate,
        )

    def list_kernel_lines(self) -> list[kernel_lines.KernelLine]:
        """The kernel lines the platform offers: the DSPy minors a deployment runs on, in its order."""
        self._check_active()
        return kernel_lines.list_lines(self._http_client())

    def get_kernel_line(self, *, dspy: str) -> kernel_lines.KernelLine:
        """The line a new version on DSPy ``dspy``, a minor such as ``"3.5"``, runs on.

        Pass it as ``kernel_line=`` to ``deploy_program`` or ``redeploy``. A minor the platform does not offer,
        or offers only to versions that already run on it, fails here.

        Raises:
            ValueError: ``dspy`` is not a ``MAJOR.MINOR`` minor.
            cmpnd.kernel_lines.KernelLineNotOffered: The platform offers no line for it.
        """
        self._check_active()
        return kernel_lines.for_dspy(kernel_lines.list_lines(self._http_client()), dspy)

    def redeploy(self, deployment_id: str, *, kernel_line: kernel_lines.KernelLine, timeout: float = 300) -> Any:
        """Create a new version of a deployment's program on another kernel line, and return it when ready.

        The new version has the deployment's source and configuration and runs on
        ``kernel_line``, from ``get_kernel_line``. No tag moves: move one to the new
        version to run it, and back to roll back.
        """
        self._check_active()
        from . import deployment

        return deployment.redeploy(deployment_id, kernel_line, self._config, timeout=timeout)

    def run_deployment(
        self,
        deployment_or_id: Any,
        *,
        entrypoint: str | None = None,
        timeout: float | None = 30,
        metadata: dict[str, str] | None = None,
        tags: dict[str, str] | None = None,
        labels: dict[str, str | list[str]] | None = None,
        lm: dict[str, Any] | None = None,
        **inputs: Any,
    ) -> Any:
        """Run a deployment once on this client's account, and return its ``dspy.Prediction``.

        Sends exactly one ``POST /api/v1/deployments/{id}/runs`` and never repeats it.
        The POST asks serve to hold its reply for up to five seconds, shortened to fit
        the remaining budget, so a fast run answers inline. Otherwise the call polls
        the accepted run's status and result.

        Args:
            deployment_or_id: A ``cmpnd.DeployedProgram``, a ``d_`` deployment id, or a
                ``cmpnd.ProgramAddress`` such as ``ProgramAddress.parse("trend:canary")``.
                An address's tag resolves on the server when the run is accepted,
                and the run records the version it ran. A program name is an
                address, never a string: any other string raises ``ValueError``.
            entrypoint: Optional name of the module to run inside the deployed
                program, for a deployment that holds more than one.
            timeout: Total local submit-and-wait budget in seconds (default 30), or
                ``None`` for no local limit. The budget covers the POST, every read
                and every pause between reads.
            metadata: Optional ``dict[str, str]`` of correlation data the run's
                traces carry as labels, such as ``{"discord.message_id": "123"}``.
                It is not passed to the program.
            tags: Optional ``dict[str, str]`` the run's traces carry as labels the
                same way, over metadata of the same key.
            labels: Optional labels on every trace the run produces: a dict of
                keys to a string or a list of strings, such as
                ``{"env": "prod", "teams": ["search"]}``. A run's labels win over
                its tags and metadata of the same key. Every entry of
                ``metadata``, ``tags`` and ``labels`` must be able to become a
                label: a key under ``cmpnd.`` or ``dspy.`` is refused, because the
                SDK sets those, and so is an entry past a label cap.
            lm: Optional model selector, a dict, sent beside the inputs.
            **inputs: Program input fields, such as ``question="..."``.
                ``entrypoint``, ``timeout``, ``metadata``, ``tags``, ``labels`` and
                ``lm`` are reserved keyword names, and serve-owned names such as
                ``deployment_run_id``, ``deployment_id`` and ``lms`` are refused.

        Returns:
            A ``dspy.Prediction`` with the program's output fields. Read the run id
            with ``client.deployment_run_id(result)``. The same method accepts an
            exception from a failed run whenever serve had assigned one.

        Raises:
            ValueError: If ``deployment_or_id`` is a string but no ``d_`` id, where
                the message names the ``cmpnd.ProgramAddress.parse`` call that runs
                it as a program name. Also if an entry of ``metadata``, ``tags`` or
                ``labels`` cannot be a label, because its key is reserved or invalid
                or it breaks a label cap, or the three hold more than 128 distinct
                keys, where the message names the argument, the key and the rule.
                No request is sent.
            TypeError: If ``timeout`` is not a positive number or ``None``, if
                metadata or tags is not a ``dict[str, str]``, if a selector has the
                wrong type, if an input uses a serve-owned name, or if
                ``deployment_or_id`` is neither a deployment, an id nor an address.
            RuntimeError: If a response breaks the run contract. Serve's not-ready
                ``409`` and ``422`` refusals are ``RuntimeError`` instances that
                are also ``httpx.HTTPStatusError``.
            httpx.HTTPStatusError: If serve refuses the submission or a status or
                result read, carrying that response. A deployment of another
                account answers ``404``.
            RunFailed: If the accepted run failed, with its ``run_id``, ``trace_id``
                and serve's retained ``error`` and ``result``.
            RunCancelled: If the accepted run was cancelled. It is a ``RunFailed``.
            RetryableProviderError: If the stored failure is a retryable provider
                failure. No run is started again automatically.
            RunSubmissionUncertain: If the POST reply was lost or was a server
                error, so serve may have accepted the run.
            RunNotSubmitted: If no connection to serve opened, after a few
                attempts inside the budget. Nothing was sent. It is a
                ``RunSubmissionUncertain``.
            RunWaitTimeout: If the local budget ends before the answer arrives.
            deployment_runs.RunResultLost: If Cmpnd lost the answer before saving it.
            RunResultExpired: If the answer expired or was erased before it was read.
        """
        self._check_active()
        _refuse_program_name_selector(inputs, "run_deployment")
        from . import execution

        return execution.run_deployment(
            deployment_or_id,
            inputs,
            config=self._config,
            timeout=timeout,
            metadata=metadata,
            tags=tags,
            labels=labels,
            program_name=entrypoint,
            lm=lm,
        )

    def _deployment_id(self, deployment_or_id: Any) -> str:
        """The ``d_`` id a deployment, an id or a ``cmpnd.ProgramAddress`` names now.

        Any other string is refused before a request; see ``deployment_runs.deployment_id_of``.
        """
        from . import _http, deployment_runs, versions

        if isinstance(deployment_or_id, versions.ProgramAddress):
            return versions.resolve_version(
                _http.ApiClient(self._config.api_key, self._config.endpoints), deployment_or_id
            )
        return deployment_runs.deployment_id_of(deployment_or_id)

    def deployment_run_id(self, result_or_error: Any) -> str | None:
        """The run id of a ``run_deployment`` prediction or exception.

        The id lives outside the prediction's output fields. A failure before serve
        accepted a run, including an uncertain submission, has no run id and returns
        ``None``.
        """
        from . import execution

        return execution.deployment_run_id(result_or_error)

    def get_trace_id(self, result_or_error: Any) -> str | None:
        """The root trace id of a ``run_deployment`` prediction or exception.

        It reads the id serve returned with the settled run and sends no
        request. ``get_trace`` opens the trace.
        The id lives outside the prediction's output fields. A run that stored no
        trace, a server that names none, and a failure before serve accepted a run
        all return ``None``.
        """
        from . import execution

        return execution.get_trace_id(result_or_error)

    def submit_deployment_run(
        self,
        deployment_or_id: Any,
        inputs: dict[str, Any],
        *,
        entrypoint: str | None = None,
        lm: dict[str, Any] | None = None,
        metadata: dict[str, str] | None = None,
        tags: dict[str, str] | None = None,
        labels: dict[str, str | list[str]] | None = None,
        timeout: float | None = 30,
    ) -> dict[str, Any]:
        """Submit one run on this client's account, and return the accepted run envelope without waiting.

        ``entrypoint`` and ``lm`` select the module and model and travel beside
        ``inputs``. ``inputs`` holds only the program's inputs, so this is the call for a
        program whose input is named ``lm`` or ``program_name``, which
        ``run_deployment`` cannot take as keywords. ``metadata``, ``tags`` and ``labels``
        label the run's traces, and are checked before sending, as ``run_deployment``'s
        are. Read the outcome with ``wait_deployment_run``.
        """
        self._check_active()
        from . import deployment_runs

        return deployment_runs.submit_deployment_run(
            deployment_or_id,
            inputs,
            program_name=entrypoint,
            lm=lm,
            metadata=metadata,
            tags=tags,
            labels=labels,
            timeout=timeout,
            config=self._config,
        )

    def list_deployment_runs(
        self,
        deployment_or_id: Any = None,
        *,
        status: str | None = None,
        result_available: bool | None = None,
        accepted_after: str | None = None,
        accepted_before: str | None = None,
        limit: int = 50,
        offset: int = 0,
        cursor: str | None = None,
        timeout: float | None = 30,
    ) -> dict[str, Any]:
        """Run headers on one deployment, or on every deployment of this client's account.

        Pages by ``limit`` and ``offset``. The response's ``total`` counts the
        matching runs, and its ``has_more`` says whether another page follows.
        ``cursor`` is deprecated: it still pages from a previous response's
        ``next_cursor``, and cannot be combined with an offset.
        """
        self._check_active()
        from . import deployment_runs

        return deployment_runs.list_deployment_runs(
            self._deployment_id(deployment_or_id) if deployment_or_id is not None else None,
            status=status,
            result_available=result_available,
            accepted_after=accepted_after,
            accepted_before=accepted_before,
            limit=limit,
            offset=offset,
            cursor=cursor,
            timeout=timeout,
            config=self._config,
        )

    def get_deployment_run(self, run_id: str, *, timeout: float | None = 30) -> dict[str, Any]:
        """Read one run's header without fetching its retained answer."""
        self._check_active()
        from . import deployment_runs

        return deployment_runs.get_deployment_run(run_id, timeout=timeout, config=self._config)

    def cancel_deployment_run(self, run_id: str, *, timeout: float | None = 30) -> dict[str, Any]:
        """Request cancellation and return the current header without waiting.

        ``cancel_requested_at`` records the first request. A running program can
        still finish or fail. Use ``wait_deployment_run`` to read the outcome.
        If the run already ended, the request leaves its header unchanged.
        """
        self._check_active()
        from . import deployment_runs

        deadline = deployment_runs._deadline(timeout)
        with deployment_runs.client_for(self._config) as client:
            return client.cancel(run_id, deadline)

    def get_deployment_run_result(self, run_id: str, *, timeout: float | None = 30) -> dict[str, Any]:
        """Wait up to the local timeout for the saved output or error envelope."""
        self._check_active()
        from . import deployment_runs

        return deployment_runs.get_deployment_run_result(run_id, timeout=timeout, config=self._config)

    def wait_deployment_run(self, run_id: str, *, timeout: float | None = 30) -> dict[str, Any]:
        """Poll one accepted run until its retained answer is ready or the budget ends."""
        self._check_active()
        from . import deployment_runs

        return deployment_runs.wait_deployment_run(run_id, timeout=timeout, config=self._config)

    def optimize_deployment(
        self,
        deployment_or_id: Any,
        optimizer: str = "gepa",
        *,
        trainset: list[Any],
        valset: list[Any] | None = None,
        metric: Any,
        input_fields: list[str] | None = None,
        proposer: Any = None,
        config: dict[str, Any] | None = None,
        reflection_lm: Any = None,
        lms: dict[str, Any] | None = None,
        provider: credentials.Provider | None = None,
        credential: credentials.Provider | None = None,
        max_metric_calls: int | None = None,
        auto: str | None = None,
        max_proposals: int | None = None,
        may_author_code: bool | None = None,
        seed: int = 0,
        poll_interval: float = 3.0,
        timeout: float = 600.0,
        labels: dict[str, str | list[str]] | None = None,
    ) -> Any:
        """Optimize a deployment on the platform, on this client's account, and return the best deployment.

        Runs one optimization: upload the optimization bundle, wait for the run to
        settle, and return its result deployment. Deploy the program first with
        ``deploy_program``. The optimization belongs to the deployment's program, and
        the program's model comes from the deployment.

        Args:
            deployment_or_id: The ``cmpnd.DeployedProgram`` to optimize, its
                deployment id, or a ``cmpnd.ProgramAddress``, which names the version
                its tag points at when the call starts.
            optimizer: ``"gepa"`` (the default), ``"reanchor"`` or ``"side_questions"``.
                The decision optimizers require a DSPy 3.5 deployment. ReAnchor uses
                no budget or proposer. SideQuestions takes a proposer or reflection
                model and defaults to three proposals.
                ``"bootstrap_fewshot"`` and ``"random_search"`` are retired and raise
                :class:`ValueError` before any network call.
            trainset: Training examples (``dspy.Example`` or dicts). Each row states
                which of its fields the program is called with, as DSPy's own
                optimizers require: ``dspy.Example(...).with_inputs("question")``.
                Every other field is a label the metric scores against.
            valset: Validation examples, split the same way. Optional for decision optimizers.
            metric: Decision optimizers accept a scalar metric ``(gold, pred)``.
                GEPA needs a feedback metric
                (gold, pred, trace, pred_name, pred_trace) returning
                ``dspy.Prediction(score=, feedback=)``. Its proposer reads that feedback
                to write the next instruction. The SDK checks the metric exactly as
                ``dspy.GEPA`` does, before any network call.

                **A metric that wants a model of its own declares a sixth parameter,
                ``lms``**, and is handed the run's named LMs by name::

                    def faithfulness(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
                        verdict = dspy.Predict("document, summary -> score: float")(
                            document=gold.document, summary=pred.summary,
                            lm=lms["critic"],
                        )

                The names are the keys of the ``lms`` argument below, each an LM the
                platform holds an authority for; a name the run did not declare raises
                at the metric, listing the ones it did. A metric that omits the
                parameter never sees it, and a metric that builds a ``dspy.Predict``
                without one runs on the program's own model. Adding the parameter does
                not change what the metric is, as long as ``lms`` has a default:
                ``dspy.GEPA``'s check binds the five arguments and nothing else.
            input_fields: The input fields of every row that states no split of its
                own, such as a plain dict. A row that states one with ``with_inputs``
                keeps it, and must agree with ``input_fields`` when both are given. A
                row that states none, with no ``input_fields``, raises
                :class:`ValueError` before any network call.
            proposer: For SideQuestions, a function that returns a list of question
                dicts with ``name`` and ``instructions``. It takes ``original``,
                ``current``, ``weights``, ``examples`` and ``max_questions``
                positionally and ``task_context`` by keyword.
                For GEPA, the run's own instruction proposer. A GEPA run that names
                none runs DSPy's ``InstructionProposer()`` with ``reflection_lm``, as
                ``dspy.GEPA`` does locally, which is what most runs want.

                A ``dspy.teleprompt.gepa.InstructionProposer`` instance is accepted as
                is. Its settings travel, and the sandbox builds the same proposer from
                them: ``skills``, ``additional_instructions``, ``base_instructions``,
                ``max_chars`` and ``truncate_history_outputs``. One built with an
                ``adapter=`` of its own is refused, since an adapter is code.

                GEPA improves a program by rewriting each component's instruction from
                the execution traces and the metric's feedback. This is that step, in
                your hands::

                    def propose(candidate, reflective_dataset, components, lms=None):
                        rewritten = {}
                        for component in components:
                            records = reflective_dataset[component]
                            ...
                            rewritten[component] = new_instruction
                        return rewritten

                    client.optimize_deployment(deployment, ..., proposer=propose,
                                               lms={"proposer-lm": dspy.LM("openai/gpt-6-luna")})

                ``candidate`` maps component name to the instruction it currently holds,
                ``reflective_dataset`` maps each component to the records worth
                reflecting on, and ``components`` is what this turn may rewrite — a
                proposal naming anything else is refused, naming it. Return only the
                components you rewrote; a missing one means "no proposal for this one",
                which is an honest answer and costs the run nothing.

                **It runs where your metric runs** — in a fresh sandbox per turn, from
                its recovered source, reaching models only through the bindings the run
                declared. Three consequences worth knowing before you write one:

                * **It has no filesystem.** Reference material a proposer wants at hand
                  — a style guide, a rubric, examples of good instructions — is a
                  module-level string constant in the same file, which travels with the
                  recovered source. A path it would open resolves to nothing.
                * **Its model is the reflection model.** It is called inside
                  ``dspy.context(lm=reflection_lm)``, as ``dspy.GEPA`` calls it, so a
                  ``dspy.Predict`` it builds writes with ``reflection_lm``. To reach
                  another model, add an ``lms`` parameter: it is handed the run's named
                  LMs by name, exactly as a metric is, and the names are the keys of
                  ``lms`` above.
                * **It is called once per proposal and keeps nothing.** Each turn is a
                  fresh instance, so state cannot accumulate across iterations.

                A lambda, a C callable, or a signature that cannot take that call is
                refused before any network call. And a run whose proposals all fail — or
                all come back empty — stops after one iteration saying so, rather than
                spending its whole budget to report no improvement.
            config: Optimizer-specific config forwarded to the deploy stack
                (allow-listed server-side). ``seed`` is managed by the loop. The
                budget may also be set here — ``max_full_evals`` only lives here —
                but not in both places at once. It takes ``dspy.GEPA``'s search
                settings by their ``dspy.GEPA`` names, each meaning what it means
                locally and defaulting to DSPy's value: ``component_selector``
                (``"round_robin"`` or ``"all"``), ``skip_perfect_score``,
                ``perfect_score``, ``use_merge``, ``max_merge_invocations``,
                ``add_format_failure_as_feedback``, ``reflection_minibatch_size`` and
                ``candidate_selection_strategy``. Each value is read as a local
                ``dspy.GEPA`` reads it, so ``skip_perfect_score=None`` is ``False``, and
                a value a local run refuses or fails on raises the local run's error
                before any network call. A hosted run samples its minibatches with
                GEPA's default ``"epoch_shuffled"`` sampler, so any other
                ``batch_sampler`` raises :class:`ValueError` before any network call.
            reflection_lm: **Required** — the model that proposes new instructions.
                The search is only as good as it is, so this is a strong model,
                typically not the one being optimized. Pass the ``dspy.LM`` you would
                hand upstream GEPA (``dspy.LM("openai/gpt-6-luna",
                max_tokens=32000)``) and its sampling reaches the provider; a bare
                model name is the same LM with no sampling of its own. Its name lands
                in ``config["reflection_model"]``, which is what the server
                establishes this run's reflection provider from, and its sampling in
                ``config["reflection_sampling"]``, which only the optimizer
                reads. A ``model_type`` other than DSPy's default, ``"chat"`` or
                ``"responses"``, lands in ``config["reflection_model_type"]``, and the
                hosted reflection model runs on the API DSPy selects for it. A reflection
                turn that names no output cap or temperature gets the platform's (a
                large ``max_tokens`` and ``temperature=1.0``). To send none and let
                the model's own defaults apply, pass the model name as a string and
                set those keys to ``None`` in ``config["reflection_sampling"]``, e.g.
                ``{"max_tokens": None, "temperature": None}``. The run spends a sealed
                key, so a key on a bare LM is refused rather than dropped
                without a word. Wrap the LM as ``cmpnd.HostedLM(lm)`` to keep a key
                your laptop runs spend: the wrapper leaves it on this machine. Its
                ``api_base`` is not sent, because the provider's address decides
                where a hosted call goes. ``cmpnd.HostedLM(lm, provider=p)`` names
                the provider reflection spends. The server refuses a gepa run
                that names no reflection model rather than substituting the
                deployment's own, because that substitution is silent: an undersized
                reflection model yields truncated proposals, which gepa reports as
                having nothing to propose, so the run completes having learned
                nothing.
            lms: The LMs this run declares under names of its own — anything that is
                not a predictor of the program and wants its own model. Each is the
                ``dspy.LM`` you would build anywhere else (or a bare model name, for
                one with no sampling of its own), and the name is what selects it::

                    lms={"critic": dspy.LM("openai/gpt-6-luna", max_tokens=4000)}

                The metric is what wants this today: it reaches a model the same way a
                program's predictors do, and it selects one by name through its own
                ``lms`` parameter — see ``metric`` above. A model the org holds no
                provider for is refused at dispatch, naming it, before the run
                starts; a key on one of these LMs is refused here unless
                ``cmpnd.HostedLM`` wraps it, as on ``reflection_lm``.
                ``"default-lm"`` is the one name the platform reserves — it is the
                program's own model, which comes from the deployment — so declaring it
                is refused rather than silently ranked against the platform's.

                An LM DSPy reads as a System One model, such as
                ``dspy.LM("typesafe:jev-latest")`` on DSPy 3.5, is a System One
                binding, with no sampling. A binding names the provider it spends
                through a wrapper: ``cmpnd.HostedLM(lm, provider=p)``, which keeps
                the LM's protocol, or ``cmpnd.SystemOne(model, provider=p)``, which
                declares a System One model where the LM cannot.
                ``reflection_lm`` takes ``cmpnd.HostedLM`` too, and refuses a
                System One model, because reflection is a chat model.
            provider: The run's provider, from ``client.get_provider(NAME)``.
                Every binding that names no provider of its own spends it: the
                program's model, the reflection model and each entry of ``lms``.
                Without one, those bindings spend the organization's default. The
                platform refuses a provider whose endpoint does not serve a
                binding's protocol, such as a chat-only provider behind a
                ``cmpnd.SystemOne`` binding.
            credential: Deprecated name of ``provider``. It still works and warns.
            max_metric_calls: GEPA requires a budget. This sets the ceiling on metric
                calls, which is one call per rollout. Pass this, ``max_proposals``,
                both, or ``auto`` (or ``config["max_full_evals"]``) alone. The
                optimizer refuses to choose for you, so that a run's spend is
                always something you asked for — and this refusal happens here,
                before any network call, rather than as a failed run.
            auto: The budget as a t-shirt size — ``"light"``, ``"medium"`` or
                ``"heavy"`` — sized from the program's predictor count and the
                valset, using GEPA's own settings. Easier to reach for than a call
                count when you do not yet know what a run costs.
            max_proposals: The budget as a number of proposals. A proposal sends
                one minibatch's results to the reflection model and gets one new
                candidate back, and the run stops after this many, accepted or
                rejected. Alone, the platform derives a metric-call ceiling from
                the dataset sizes. With ``max_metric_calls``, the run stops at
                whichever it reaches first.
            may_author_code: Whether this run may rewrite the SOURCE of the program's
                ``dspy.Flex`` submodules, rather than only their instructions. Left
                unset, the platform's answer is yes — writing a ``dspy.Flex`` is
                already asking for its source to be optimized.

                Pass ``False`` for "improve my prompts, don't rewrite my code" on a
                program that has both: a cheaper, lower-variance search that still
                optimizes every ordinary predictor and leaves each ``dspy.Flex`` at
                the source you deployed. A program with no ``dspy.Flex`` in it is
                unaffected either way.
            seed: The search's random seed (default 0).
            poll_interval: Seconds between status polls (default 3.0).
            timeout: Polling timeout in seconds (default 600). Also the outer bound
                on riding through transient answers: the run's backoff waits are
                clipped by it rather than extending the wait past it.
            labels: Optional labels on every trace the run produces, its rollouts,
                metric calls and reflections: a dict of keys to a string or a list
                of strings, such as ``{"experiment": "tone-v3", "teams": ["search"]}``.
                Search the run's traces by them as by any label. The rules are
                ``run_deployment``'s: a key under ``cmpnd.`` or ``dspy.`` is refused,
                because the SDK sets those, and so is a label past a cap.

        Returns:
            The run's result ``cmpnd.DeployedProgram``. Run it with ``run_deployment``.
            Its ``.score`` is the run's best score (``None`` if the server returned no
            scores).

        Raises:
            ValueError: A retired optimizer, an unknown one, a proposer the sandbox
                could not call or whose source cannot be recovered, or a label that
                breaks a label rule.
            OptimizeError: A 4xx initiating the run (e.g. 409 mismatch).
            OptimizeFailed: The run transitioned to ``status="failed"``.
            TypeError: A metric ``dspy.GEPA`` refuses, with DSPy's own message; a
                string for ``provider``; or both ``provider`` and ``credential``. Look a
                provider up with ``get_provider``.
        """
        self._check_active()
        chosen = credentials.chosen(provider, credential, "cmpnd.Client.optimize_deployment")
        from . import optimization

        if config and "batch_sampler" in config:
            # Before the target resolves: a ProgramAddress costs a request.
            optimization.check_batch_sampler(config["batch_sampler"])
        return optimization.optimize_deployment(
            self._deployment_id(deployment_or_id),
            cfg=self._config,
            optimizer=optimizer,
            trainset=trainset,
            valset=valset,
            metric=metric,
            input_fields=input_fields,
            proposer=proposer,
            config=config,
            reflection_lm=reflection_lm,
            lms=lms,
            credential=chosen,
            max_metric_calls=max_metric_calls,
            auto=auto,
            max_proposals=max_proposals,
            may_author_code=may_author_code,
            seed=seed,
            poll_interval=poll_interval,
            timeout=timeout,
            labels=labels,
        )

    def continue_optimization(
        self,
        run: Any,
        *,
        candidate: str | None = None,
        model: str | None = None,
        provider: credentials.Provider | None = None,
        credential: credentials.Provider | None = None,
        reflection_model: str | None = None,
        reflection_provider: credentials.Provider | None = None,
        max_metric_calls: int | None = None,
        auto: str | None = None,
        max_proposals: int | None = None,
        poll_interval: float = 3.0,
        timeout: float = 600.0,
        labels: dict[str, str | list[str]] | None = None,
        lm_overrides: LMOverrides | None = None,
    ) -> Any:
        """Run a new optimization from one candidate of a completed one, and return its best program.

        The new run is a fresh search that starts from the chosen candidate, with its own
        budget. It reuses the completed run's training and validation data and its
        configuration, so nothing is uploaded::

            best = client.optimize_deployment(deployed, ..., max_metric_calls=120)
            better = client.continue_optimization(best, max_metric_calls=120)

        With ``model``, the new run is a model sweep: the candidate runs and optimizes on
        that student model instead of the completed run's. A loop over models compares
        them on one task::

            for model in ["openai/gpt-4o-mini", "openai/gpt-4.1-nano"]:
                swept = client.continue_optimization(best, model=model, auto="light")
                print(model, swept.score)

        With ``reflection_model``, the new run proposes its instructions with that model
        instead of the completed run's. The candidate's program never calls the
        reflection model, so the student model stays as it was::

            rethought = client.continue_optimization(best, reflection_model="openai/gpt-5", auto="light")

        With ``lm_overrides``, the new run sets the student's sampling parameters over the
        completed run's, key by key. A loop over efforts compares them on one model::

            for effort in ["low", "high"]:
                tuned = client.continue_optimization(
                    best, lm_overrides=cmpnd.LMOverrides(reasoning_effort=effort), auto="light"
                )
                print(effort, tuned.score)

        Args:
            run: The completed run's ``op_`` id, or the ``DeployedProgram`` an
                optimization returned.
            candidate: The ``ca_`` id of the candidate to start from, as
                ``list_candidates`` and ``cmpnd optimizations candidates`` list it. The
                default is the run's best.
            model: The student model the new run spends, as a deploy records it, for
                example ``"openai/gpt-4o-mini"``. The default is the completed run's.
                Only the program's own model changes: a predictor with its own LM and
                the run's ``lms`` stay as the completed run had them, and the
                reflection model changes only through ``reflection_model``.
            provider: The provider the student model spends, from
                ``client.get_provider(NAME)``. The default is the completed run's.
            credential: Deprecated name of ``provider``. It still works and warns.
            reflection_model: The model that proposes the new run's instructions, for
                example ``"openai/gpt-5"``. The default is the completed run's. The new
                run keeps the completed run's reflection sampling, such as its
                ``max_tokens``. It keeps the completed run's reflection ``model_type``
                only while the model stays the same: another model runs on DSPy's
                default.
            reflection_provider: The provider the reflection model spends, from
                ``client.get_provider(NAME)``. The default is the provider the
                completed run's reflection model spent, even when ``provider`` moves
                the student to another.
            max_metric_calls: The budget as a ceiling on metric calls. Pass this,
                ``max_proposals``, both, or ``auto`` alone.
            auto: The budget as ``"light"``, ``"medium"`` or ``"heavy"``.
            max_proposals: The budget as a number of proposals, counted from zero
                for the new run, as on ``optimize_deployment``.
            poll_interval: Seconds between status polls (default 3.0).
            timeout: Polling timeout in seconds (default 600).
            labels: Labels on every trace the new run produces, as on
                ``optimize_deployment``. The default is the completed run's labels,
                and ``{}`` starts the new run with none.
            lm_overrides: The student's sampling parameters, such as
                ``reasoning_effort``, ``max_tokens`` or ``temperature``, as a
                ``cmpnd.LMOverrides``. Each one it sets replaces the completed run's
                value for the new run and the version it finds, and a key it leaves out
                keeps the completed run's. It cannot set ``model``: pass ``model``.
                A setting cannot be removed yet.

        Returns:
            The new run's best program, a ``cmpnd.DeployedProgram``, as
            ``optimize_deployment`` returns.

        Raises:
            ValueError: No budget or a pair of budgets other than ``max_proposals``
                with ``max_metric_calls``, a ``DeployedProgram`` that no
                optimization produced, a label that breaks a label rule, or
                ``lm_overrides`` that set ``model``.
            TypeError: ``provider`` or ``reflection_provider`` is a string, or both
                ``provider`` and ``credential`` are given. Look a provider up with
                ``get_provider``.
            OptimizeError: The platform refused the continuation. Its ``error_code``
                says why, for example ``not_completed``, ``unknown_candidate`` or
                ``no_credential``. A platform that predates ``reflection_model``
                ignores it and starts the run on the completed run's reflection
                model, so this raises ``reflection_model_unsupported``, naming that
                run in ``optimization_id`` to cancel. A platform that predates
                ``lm_overrides`` raises ``lm_overrides_unsupported`` the same way.
            OptimizeFailed: The new run transitioned to ``status="failed"``.
        """
        self._check_active()
        chosen = credentials.chosen(provider, credential, "cmpnd.Client.continue_optimization")
        credential_name = credentials.name_of(chosen, "cmpnd.Client.continue_optimization(provider=)")
        reflection_credential_name = credentials.name_of(
            reflection_provider, "cmpnd.Client.continue_optimization(reflection_provider=)"
        )
        from . import execution, optimization

        run_id = run.optimization_run_id if isinstance(run, execution.DeployedProgram) else run
        if not run_id:
            raise ValueError(
                f"deployment {run} is not the result of an optimization this client ran; pass the run's op_ id"
            )
        return optimization.continue_optimization(
            run_id,
            cfg=self._config,
            candidate=candidate,
            model=model,
            credential_name=credential_name,
            reflection_model=reflection_model,
            reflection_credential_name=reflection_credential_name,
            max_metric_calls=max_metric_calls,
            auto=auto,
            max_proposals=max_proposals,
            poll_interval=poll_interval,
            timeout=timeout,
            labels=labels,
            lm_overrides=lm_overrides,
        )

    def pause_optimization(self, run: Any) -> dict[str, Any]:
        """Pause a hosted optimization run, keeping its search to resume later.

        Serve stops the run's search once it holds a checkpoint, at most one iteration
        later, and keeps the checkpoint. A paused run spends nothing, and its time does
        not count against the run's ceiling. The iteration in flight when the search
        stops is lost, and the metric calls it spent stay charged.

        Args:
            run: The run's ``op_`` id, or the ``OptimizeError`` or ``DeployedProgram``
                that names it.

        Returns:
            Serve's answer: ``{"optimization_id", "status"}``, where ``status`` is
            ``pausing`` until the pause holds and ``paused`` after.

        Raises:
            OptimizeError: Serve refused. Its ``error_code`` says why: ``not_dispatched``
                for a run still waiting in serve's queue, ``not_hosted`` for a run serve
                does not drive, or ``ended`` for a run that already ended.
        """
        self._check_active()
        from . import optimization

        return optimization.pause_optimization(_run_id_of(run), cfg=self._config)

    def resume_optimization(
        self,
        run: Any,
        *,
        wait: bool = True,
        poll_interval: float = 3.0,
        timeout: float = 600.0,
    ) -> Any:
        """Resume a paused optimization run from its last checkpoint, and by default wait for it.

        Serve dispatches the run once its org has room, with the configuration it
        started with, a fresh 24-hour ceiling and a fresh set of automatic resumes. The
        run keeps its budget: the metric calls it already spent stay spent::

            try:
                best = client.optimize_deployment(deployed, ..., max_metric_calls=400)
            except cmpnd.OptimizationPaused as paused:
                print(paused)  # says why, for example a refused provider key
                # ...fix the cause, then:
                best = client.resume_optimization(paused.optimization_id)

        On a run whose pause is still pending, which reads ``pausing``, the resume
        withdraws the pause and the run keeps running.

        Args:
            run: The paused run's ``op_`` id, or the ``OptimizeError`` that names it.
            wait: Wait for the run to finish and return its best program (default). With
                ``False``, return serve's answer as soon as the run is queued.
            poll_interval: Seconds between status polls (default 3.0).
            timeout: Polling timeout in seconds (default 600).

        Returns:
            The run's best program, a ``cmpnd.DeployedProgram``, as
            ``optimize_deployment`` returns, or serve's answer with ``wait=False``.

        Raises:
            OptimizeError: Serve refused. Its ``error_code`` says why: ``not_paused``,
                ``ended``, or ``pausing`` for a run serve is already stopping at its
                checkpoint. Resume that run once it reads ``paused``.
            OptimizationPaused: The run paused again while this call waited.
            OptimizeFailed: The run transitioned to ``status="failed"``.
        """
        self._check_active()
        from . import optimization

        return optimization.resume_optimization(
            _run_id_of(run), cfg=self._config, wait=wait, poll_interval=poll_interval, timeout=timeout
        )

    def cancel_optimization(self, run: Any) -> dict[str, Any]:
        """Stop an optimization run for good.

        The run's record stays, marked ``cancelled``, with what it found. Serve stops a
        hosted run's search within seconds. A stopped run cannot be resumed or continued.

        Args:
            run: The run's ``op_`` id, or the ``OptimizeError`` or ``DeployedProgram``
                that names it.

        Returns:
            Serve's answer: the run's id and status, its ``best_score``,
            ``best_candidate_id`` and ``candidates_kept``, whether its
            ``compiled_program`` can be read, and ``continuable`` (always false) with
            ``continuable_reason``.

        Raises:
            OptimizeError: The run already ended another way. Its ``error_code`` is
                serve's, and its message names the run's status.
        """
        self._check_active()
        from . import optimization

        return optimization.cancel_optimization(_run_id_of(run), cfg=self._config)

    def delete_optimization(self, run: Any) -> None:
        """Delete an optimization run, so it leaves your optimization lists.

        You can delete a run that is completed, cancelled, failed, interrupted or
        paused. Deleting an interrupted or paused run also cancels it, so the platform
        does not resume it. You cannot delete a run that is running, pausing or queued.
        Cancel it with ``cancel_optimization`` first. The run's traces stay.

        Args:
            run: The run's ``op_`` id, or the ``OptimizeError`` or ``DeployedProgram``
                that names it.

        Raises:
            OptimizeError: Serve refused. Its message is serve's, and its
                ``error_code`` says why: ``optimization_in_progress`` for a run that
                is running, pausing or queued, with the status in ``values``, or
                ``optimization_not_found`` for a run your organization does not hold.
        """
        self._check_active()
        from . import optimization

        optimization.delete_optimization(_run_id_of(run), cfg=self._config)

    # -- data surface (flat verb-object over the client's credentials) -----
    #
    # Flat methods (create_valset_entry, list_assessments, get_trace, …), so the
    # whole surface is one dir(client) away. Each delegates to a private HTTP
    # helper (_assessments / _valsets / _traces) with this client's credentials,
    # flushing the exporter before a trace read, an assessment write or a program
    # lookup so what the client's runs sent is durable first. The single-item read
    # verb is `get`.

    def _program_id(self, program: str) -> str:
        """The ``p_`` id ``program`` names, a program name or ``p_`` id, once this client's traces are sent.

        A run's traces reach serve on the exporter's thread, and the exporter makes the
        program the first time the organization uses its name. So a call that names a
        program right after ``run_program`` sends those traces first, or its lookup could
        miss the program the run made. The traces also carry the signature a valset takes
        its fields from, so a ``p_`` id waits for them too.
        """
        _exporter_pool.flush(self._config)
        return programs.program_id_for(_http.ApiClient(self._config.api_key, self._config.endpoints), program)

    def deploy_candidate(self, run_id: str, candidate_id: str) -> dict[str, Any]:
        """Create the version of an optimization's program that runs one of its candidates.

        The version runs the files of the deployment the run started from, with the
        candidate's instructions applied, so nothing is uploaded. It runs on that
        deployment's model, provider and kernel line, and no tag moves. The answer names
        the version's ``deployment_id`` and carries ``created``, which is false when the
        candidate already had a version::

            candidates = client.list_candidates("op_…")
            chosen = max(candidates, key=lambda c: c["aggregate_score"])
            version = client.deploy_candidate("op_…", chosen["candidate_id"])
        """
        self._check_active()
        from . import optimization

        return optimization.deploy_candidate(run_id, candidate_id, cfg=self._config)

    def list_candidates(self, run_id: str) -> list[dict[str, Any]]:
        """The candidates of an optimization run, to choose one to continue from.

        Each carries its ``candidate_id`` (``ca_…``), ``aggregate_score``,
        ``parent_candidate_id`` and ``instructions``, so a caller picks by what a
        candidate is::

            candidates = client.list_candidates("op_…")
            chosen = max(candidates, key=lambda c: c["aggregate_score"])
            client.continue_optimization("op_…", candidate=chosen["candidate_id"], max_metric_calls=120)
        """
        self._check_active()
        from . import optimization

        return optimization.list_candidates(run_id, cfg=self._config)

    def list_deployments(
        self,
        *,
        status: str | None = None,
        since: str | None = None,
        limit: int = 50,
        offset: int = 0,
        cursor: str | None = None,
    ) -> _deployments.DeploymentList:
        """One page of the organization's deployments, newest first.

        Returns the list itself, not the response envelope. The list's
        ``next_cursor`` continues after its last deployment: pass it as
        ``cursor`` to read the next page, or call :meth:`iter_deployments` to
        walk every page. ``next_cursor`` is ``None`` on the last page.
        ``status`` is one of ``pending``, ``parsing``, ``optimizing``, ``ready``
        or ``failed``, and ``since`` is an ISO 8601 timestamp. ``limit`` is the
        page's size and must not exceed 500, the most deployments the route
        returns per page. ``offset`` is deprecated: it reads by page number,
        warns, and must be a multiple of ``limit``.
        """
        self._check_active()
        page = _deployments.list_deployments(
            status=status,
            since=since,
            limit=limit,
            offset=offset,
            cursor=cursor,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )
        return _deployments.DeploymentList.of(page)

    def iter_deployments(
        self,
        *,
        status: str | None = None,
        since: str | None = None,
        page_size: int = 50,
    ) -> Iterator[dict[str, Any]]:
        """Every deployment :meth:`list_deployments` matches, newest first, a page at a time.

        Takes :meth:`list_deployments`'s filters. Each page continues after the
        last deployment of the page before, so a deployment made during the walk
        does not shift it, and the walk visits each deployment it reaches once.
        ``page_size`` is how many deployments each request reads, at most 500.
        The walk reads the next page only when the caller reaches the end of the
        one before.
        """
        cursor: str | None = None
        while True:
            page = self.list_deployments(status=status, since=since, limit=page_size, cursor=cursor)
            yield from page
            if page.next_cursor is None:
                return
            cursor = page.next_cursor

    def get_deployment(self, deployment_id: str) -> dict[str, Any]:
        """Fetch one deployment's record: its status, program, model and metadata."""
        self._check_active()
        return _deployments.get_deployment(deployment_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def get_deployment_source(self, deployment_id: str, path: str | None = None) -> str:
        """Read the program source a deployment stores, as text.

        Without ``path`` it returns the program file the deployment runs. A
        continuation's deployment holds the chosen candidate's program, so this
        reads what the continuation runs. ``path`` names another archive-relative
        file of the stored bundle. The file decodes with the encoding its PEP 263
        coding comment declares, and with UTF-8 when it declares none.
        """
        self._check_active()
        return _deployments.get_source(
            deployment_id, path=path, api_key=self._config.api_key, endpoint=self._config.endpoints
        )

    def get_deployment_lineage(self, deployment_id: str) -> dict[str, Any]:
        """The path from one deployment back to the version a user deployed.

        Returns ``{"deployment_id": ..., "lineage": [...]}``, nearest first, so
        ``lineage[0]`` is the deployment itself and the last step is the upload. Each
        step names its version, how it was made (``made_by``: ``upload``,
        ``optimization`` or ``redeploy``) and ``parent_deployment_id``. An optimization
        step names ``optimization_run_id`` and ``candidate_id``, the candidate of that
        run the version runs, with its ``candidate_index`` and ``candidate_score``.
        """
        self._check_active()
        return _deployments.get_lineage(deployment_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def get_deployment_state(self, deployment_id: str) -> dict[str, Any]:
        """The program state a deployment runs, and its state hash.

        Returns ``{"deployment_id", "outcome", ...}``. A ``recorded`` state carries
        ``state_hash`` and ``state``, DSPy's ``Module.save`` document with each
        predictor's instructions and demos. Two deployments with one ``state_hash``
        run the same program state. ``unavailable`` carries a ``reason``, and
        ``pending`` means serve has not recorded the state yet.
        """
        self._check_active()
        return _deployments.get_state(deployment_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def diff_deployments(self, a: str, b: str) -> dict[str, Any]:
        """Compare two deployments of one program, section by section.

        ``same_program`` says both run the same program state, and ``same`` says
        every section matches. ``components`` compares each predictor's instructions,
        demos and code. ``interface``, ``tools``, ``bindings``, ``kernel`` and
        ``source`` each hold ``same`` and both sides. Deployments of two programs
        raise the refusal ``diff_across_programs``.
        """
        self._check_active()
        return _deployments.diff(a, b, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def get_deployment_signature(self, deployment_id: str) -> DeploymentSignatureResponse:
        """Fetch one deployment's persisted artifact metadata."""
        self._check_active()
        return _deployments.get_signature(
            deployment_id,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )

    def get_provider(self, name: str) -> credentials.Provider:
        """The organization's provider named ``name``, on this client's account.

        Pass the result as ``provider=`` to ``deploy_program``, ``optimize_deployment``,
        ``continue_optimization``, ``cmpnd.HostedLM`` or ``cmpnd.SystemOne``. A mistyped
        name fails here, on the line that typed it. The ``cmpnd.Provider`` holds the
        name, the protocols its endpoint serves and its ``api_base``, and no key.

        Raises:
            TypeError: ``name`` is not a non-empty string.
            cmpnd.ProviderNotFound: The organization holds no provider under ``name``.
                The error lists the names it holds and the nearest one.
            RuntimeError: The call runs inside a hosted program, which cannot reach the
                platform.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        return credentials._get(name, self._http_client, "cmpnd.Client.get_provider")

    def list_providers(self) -> list[credentials.Provider]:
        """Every provider the organization holds, on this client's account, in the platform's order."""
        self._check_active()
        credentials._refuse_in_sandbox()
        return credentials._list(self._http_client())

    def list_models(self, provider: str | credentials.Provider) -> dict[str, Any]:
        """The models the provider's key can call, as the platform answers them.

        ``provider`` is a provider's name or a ``cmpnd.Provider``. The answer holds
        ``credential``, ``outcome``, ``truncated``, ``model_list_protocol`` and ``models``,
        plus ``message`` when the outcome is ``refused`` or ``not_listed``. It holds
        ``listed_at`` except when the platform cannot list models yet. ``model_list_protocol``
        is empty when the provider states none, and ``set_provider_model_list_protocol``
        sets one.
        The outcome is one of ``complete``, ``truncated``, ``refused``, ``not_listed``,
        ``unavailable`` and ``unreadable``. Each model has an ``id`` and a ``callable``
        of ``yes``, ``no`` or ``unknown``, and may have more fields the provider reports.

        Raises:
            TypeError: ``provider`` is neither a non-empty string nor a ``cmpnd.Provider``.
            cmpnd.ApiError: The organization holds no such provider (404), or the
                platform could not read the listing (502 or 503).
            RuntimeError: The call runs inside a hosted program, which cannot reach the
                platform.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        if isinstance(provider, credentials.Provider):
            name = provider.name
        elif isinstance(provider, str) and provider.strip():  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
            name = provider.strip()
        else:
            raise TypeError(
                f"cmpnd.Client.list_models takes a provider's name, such as 'openai', or a "
                f"cmpnd.Provider (got {provider!r})"
            )
        quoted = urllib.parse.quote(name, safe="")
        return self._http_client().get(f"/api/v1/org/credentials/{quoted}/models")

    def add_provider(
        self,
        name: str,
        *,
        type: str | None = None,
        api_key: str,
        base_url: str | None = None,
        region: str | None = None,
        model_list_protocol: str | None = None,
        force: bool = False,
    ) -> credentials.Provider:
        """Add a model provider to the organization under ``name``, and return it.

        ``type`` is the provider type, such as ``"openai"``, ``"anthropic"``,
        ``"bedrock"`` or ``"openai-compatible"``, and defaults to ``name`` when a type has
        that name. ``openai-compatible`` and ``azure`` need ``base_url``, the endpoint's
        URL up to ``/v1``. ``bedrock`` needs ``region``, such as ``"us-east-1"``. A
        ``base_url`` given for another type replaces the type's own endpoint. Adding
        under a name the organization already uses requires ``force=True`` to replace
        its key, type and base URL. ``cmpnd providers add --force`` does the same
        from a terminal. Use ``rotate_provider_key`` to change only the key.

        ``model_list_protocol`` names the shape of the provider's model list, which
        ``list_models`` reads: one of ``openai``, ``anthropic``, ``openrouter``,
        ``together_ai``, ``fireworks_ai``, ``bedrock``, ``typesafe`` or ``none``. Without
        it, the platform takes it from the type, or from the base URL's host, and
        ``openai-compatible`` states ``openai``.

        ``api_key`` is the provider's key. Read it from the environment rather than
        writing it in your code, as in ``api_key=os.environ["OPENAI_API_KEY"]``. The SDK
        never puts it in a ``repr``, an error or a log.

        The caller must be an organization owner, or hold a key with the
        ``credentials:write`` permission. The platform refuses anyone else with a 403.

        Raises:
            ValueError: The type and the fields do not describe a provider. The error
                says what to give.
            TypeError: ``name`` or ``api_key`` is not a non-empty string.
            cmpnd.ApiError: The platform refused the write.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        return _provider_writes.add(
            self._http_client(),
            name,
            type_name=type,
            api_key=api_key,
            base_url=base_url,
            region=region,
            model_list_protocol=model_list_protocol,
            force=force,
        )

    def set_provider_model_list_protocol(self, name: str | credentials.Provider, protocol: str) -> dict[str, Any]:
        """Set the shape of the provider's model list, which ``list_models`` reads, and return it.

        ``protocol`` is one of ``openai``, ``anthropic``, ``openrouter``, ``together_ai``,
        ``fireworks_ai``, ``bedrock``, ``typesafe`` or ``none``. The provider keeps its key.
        The answer holds ``name`` and ``model_list_protocol``. Only an organization owner,
        or a key with the ``credentials:write`` permission, may set it.

        Raises:
            ValueError: ``protocol`` is not a model list protocol. Nothing is sent.
            cmpnd.ApiError: The organization holds no such provider (404), or the
                platform cannot list models yet (503).
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        return _provider_writes.set_model_list_protocol(self._http_client(), name, protocol)

    def rotate_provider_key(self, name: str | credentials.Provider, *, api_key: str) -> credentials.Provider:
        """Replace the key of the provider ``name``, and return the provider.

        The provider keeps its base URL and protocols. Deploys and runs that use it move
        to the new key on their next call. ``name`` is a name or a ``cmpnd.Provider``.
        ``api_key`` follows :meth:`add_provider`'s rules, and so does who may call it.

        Raises:
            cmpnd.ProviderNotFound: The organization holds no provider under ``name``.
            TypeError: ``api_key`` is not a non-empty string.
            cmpnd.ApiError: The platform refused the write.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        return _provider_writes.rotate_key(self._http_client(), name, api_key=api_key)

    def set_default_provider(self, name: str | credentials.Provider) -> None:
        """Make the provider ``name`` the organization's default.

        The default is the provider a deploy or run spends when its code names none.
        ``name`` is a name or a ``cmpnd.Provider``. Only an organization owner, or a key
        with the ``credentials:write`` permission, may set it.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        _provider_writes.set_default(self._http_client(), name)

    def clear_default_provider(self) -> None:
        """Remove the organization's default provider.

        Afterwards a deploy or run whose code names no provider is refused. Only an
        organization owner, or a key with the ``credentials:write`` permission, may clear it.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        _provider_writes.clear_default(self._http_client())

    def remove_provider(self, name: str | credentials.Provider) -> None:
        """Remove the provider ``name`` and its key from the organization.

        Calls that use the provider stop at once, also in runs already in progress: the
        platform reads the key on each call, so no run holds a copy. ``name`` is a name or
        a ``cmpnd.Provider``. Only an organization owner, or a key with the
        ``credentials:write`` permission, may remove one.
        """
        self._check_active()
        credentials._refuse_in_sandbox()
        from . import _provider_writes

        _provider_writes.remove(self._http_client(), name)

    @_label_filter_hint
    def list_traces(
        self,
        *,
        status: str | None = None,
        query: str | None = None,
        model: str | None = None,
        program: str | None = None,
        module: str | None = None,
        deployment: str | None = None,
        tags: list[str] | None = None,
        labels: Mapping[str, str | list[str]] | None = None,
        since: str | None = None,
        until: str | None = None,
        all_history: bool = False,
        limit: int = 50,
        offset: int = 0,
        cursor: str | None = None,
    ) -> _traces.TraceList:
        """One page of the traces on this client's account, newest first.

        Returns the list itself, not the ``{traces, total, …}`` response envelope.
        The list's ``next_cursor`` continues after its last trace: pass it as
        ``cursor`` to read the next page, or call :meth:`iter_traces` to walk every
        page. ``next_cursor`` is ``None`` on the last page.
        The filters are ``cmpnd traces list``'s: ``labels`` maps a label key to a
        value, or to a list of values any of which matches, such as
        ``{"env": "prod"}``; ``program`` is a program name or ``p_`` id, and
        ``query`` searches inside that program, so a ``query`` without ``program``
        raises ``ValueError`` before anything is sent; ``module``
        is the root module's class and ``tags`` the projects. ``since`` and
        ``until`` take an ISO 8601 timestamp, a date or a duration such as
        ``30d``. ``limit`` is the page's size. ``offset`` is deprecated: it reads by
        row number, warns, and must be a multiple of ``limit``.

        The call first sends the traces this client has exported. Serve folds a
        trace into the list after it stores it, so a trace exported just before
        this call can be missing from it; it appears once serve has folded it,
        typically within a few seconds.
        """
        if isinstance(tags, Mapping):
            raise TypeError(
                "Client.list_traces() takes labels= to filter label keys. tags= takes a list of project names."
            )
        _traces.require_program_for_query(query, program)
        self._check_active()
        _exporter_pool.flush(self._config)
        page = _traces.list(
            status=status,
            query=query,
            model=model,
            program=program,
            module=module,
            deployment=deployment,
            tags=tags,
            labels=labels,
            since=since,
            until=until,
            all_history=all_history,
            limit=limit,
            offset=offset,
            cursor=cursor,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )
        return _traces.TraceList.of(page)

    def iter_traces(
        self,
        *,
        status: str | None = None,
        query: str | None = None,
        model: str | None = None,
        program: str | None = None,
        module: str | None = None,
        deployment: str | None = None,
        tags: list[str] | None = None,
        labels: Mapping[str, str | list[str]] | None = None,
        since: str | None = None,
        until: str | None = None,
        all_history: bool = False,
        page_size: int = 50,
    ) -> Iterator[dict[str, Any]]:
        """Every trace :meth:`list_traces` matches, newest first, a page at a time.

        Takes :meth:`list_traces`'s filters. Each page continues after the last
        trace of the page before, so a trace that arrives during the walk does not
        shift it, and the walk visits each trace it reaches once. ``page_size`` is
        how many traces each request reads. The walk reads the next page only when
        the caller reaches the end of the one before.

        The walk reads the window of its first page to the end: the server's
        default window and a relative ``since`` or ``until`` resolve once, when
        the walk starts, so a slow walk keeps the older traces that matched then.
        With ``all_history`` each page reads the widest window the server allows.
        """
        # Resolve the caller's bounds once, at full precision, so every page sends
        # the same ones.
        if since is not None:
            since = _timespec.resolve_search_time(since)
        if until is not None:
            until = _timespec.resolve_search_time(until, end_of_day=True)
        cursor: str | None = None
        while True:
            page = self.list_traces(
                status=status,
                query=query,
                model=model,
                program=program,
                module=module,
                deployment=deployment,
                tags=tags,
                labels=labels,
                since=since,
                until=until,
                all_history=all_history,
                limit=page_size,
                cursor=cursor,
            )
            if cursor is None and since is None and not all_history:
                # The server chose the window: read every later page over it. The
                # answer names it in whole seconds, which widens it by less than one.
                since = page.start_time_from
            yield from page
            if page.next_cursor is None:
                return
            cursor = page.next_cursor

    def list_labels(
        self,
        key: str | None = None,
        *,
        include_hidden: bool = False,
        after: str | None = None,
        after_key: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """The label keys this client's account's traces carry, each with its values and counts.

        Returns the ``keys`` list itself. Each key holds its ``trace_count``,
        ``value_count``, ``faceted`` and a page of ``values``, each value with its
        ``trace_count``. Serve answers up to 500 keys at a time; with no ``key``,
        this reads every page of keys from ``after_key`` on, so the list holds every
        key after it. ``key`` lists that key alone, and ``after`` pages its values
        past one, from the ``next_after`` the key answered. ``limit`` is the values
        per key, 1 to 500. ``include_hidden`` also lists the values hidden from the
        label picker, marked ``hidden``.
        """
        self._check_active()
        from . import _label_vocabulary

        keys: list[dict[str, Any]] = []
        while True:
            vocabulary = _label_vocabulary.list_vocabulary(
                self._http_client(),
                key=key,
                include_hidden=include_hidden,
                after=after,
                after_key=after_key,
                limit=limit,
            )
            keys.extend(vocabulary.get("keys", []))
            after_key = vocabulary.get("next_after_key") if key is None else None
            if not after_key:
                return keys

    def hide_label_value(self, key: str, value: str) -> None:
        """Hide one label value from the label picker and from ``list_labels``.

        The hide never touches a trace, so a search for the value still finds it.
        """
        self._check_active()
        from . import _label_vocabulary

        _label_vocabulary.set_hidden(self._http_client(), key, value, hidden=True)

    def show_label_value(self, key: str, value: str) -> None:
        """Show a hidden label value in the label picker and in ``list_labels`` again."""
        self._check_active()
        from . import _label_vocabulary

        _label_vocabulary.set_hidden(self._http_client(), key, value, hidden=False)

    def _http_client(self) -> Any:
        """A transport on this client's credentials."""
        from . import _http

        return _http.ApiClient(self._config.api_key, self._config.endpoints)

    def get_trace(self, trace_id: str, *, expand: bool = False) -> dict[str, Any]:
        """Fetch one trace and every span, walking the route's pages.

        Returns ``{"schema_version": 3, "trace": {...}, "spans": [...],
        "changes_token": ...}``. Span bodies are as stored: a value an earlier
        span recorded is a ``_same_as`` or ``_extends`` reference to it.
        ``expand=True`` resolves every reference.
        """
        self._check_active()
        _exporter_pool.flush(self._config)
        return _traces.show(trace_id, expand=expand, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def create_assessment(
        self,
        trace_id: str,
        *,
        conclusion: Literal["up", "down", "neutral"] = "neutral",
        body: str | None = None,
        annotations: list[tuple[str, str, str]] | None = None,
    ) -> dict[str, Any]:
        """Record a judgement of a trace. An omitted conclusion is neutral.

        ``annotations`` attach notes to typed targets, each a ``(kind, ref,
        note)`` tuple — ``kind`` is ``"span"`` (``ref`` is a span id) or
        ``"output"`` (``ref`` is an RFC 6901 JSON pointer like ``/trends/2``),
        e.g. ``annotations=[("output", "/trends/2", "the third trend"),
        ("span", "a1b2c3", "wrong field")]``.
        """
        self._check_active()
        _exporter_pool.flush(self._config)  # the referenced trace must be durable first
        return _assessments.create(
            trace_id,
            conclusion=conclusion,
            body=body,
            annotations=annotations,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )

    def list_assessments(
        self, program: str | None = None, *, trace_id: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        """Assessments newest first (paged by limit/offset).

        Pass exactly one of ``program`` (all of that program's assessments, named by
        its name or ``p_`` id) or ``trace_id`` (one trace's assessments).
        """
        self._check_active()
        if program is not None and trace_id is not None:
            raise ValueError("pass exactly one of program or trace_id")
        page = _assessments.list(
            self._program_id(program) if program is not None else None,
            trace_id=trace_id,
            limit=limit,
            offset=offset,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )
        return page.get("assessments", [])

    def get_assessment(self, assessment_id: str) -> dict[str, Any]:
        """Fetch one assessment with its annotations."""
        self._check_active()
        return _assessments.get(assessment_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def delete_assessment(self, assessment_id: str) -> None:
        """Delete one assessment. Raises if it does not exist."""
        self._check_active()
        _assessments.delete(assessment_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def push_eval(
        self, program: str, name: str, evaluate: Any, *, lms: dict[str, Any] | None = None
    ) -> program_evals.ProgramEval:
        """Push a ``dspy.Evaluate`` to ``program`` as the platform eval ``name``.

        ``program`` is a program name or ``p_`` id. The eval's devset rows must state their
        inputs with ``with_inputs``, and its metric must be a module-level ``def`` taking
        ``(example, pred)``. The judges the metric spends are ``dspy.settings.lm`` at push time,
        recorded as ``judge-lm``, and each LM in ``lms``, recorded under its name. The push
        prints each recorded judge and sends no credential.
        """
        self._check_active()
        return program_evals.push(
            _http.ApiClient(self._config.api_key, self._config.endpoints),
            self._program_id(program),
            name,
            evaluate,
            lms,
            api_key=self._config.api_key,
        )

    def list_evals(self, program: str) -> list[program_evals.ProgramEval]:
        """The ready evals of ``program``, a program name or ``p_`` id."""
        self._check_active()
        return program_evals.list_evals(
            _http.ApiClient(self._config.api_key, self._config.endpoints), self._program_id(program)
        )

    def run_eval(self, program: str, name: str, deployment: Any) -> program_evals.EvalRun:
        """Start the eval ``name`` on ``deployment``, a ``d_`` id, a deployed program or a ``ProgramAddress``.

        ``program`` names the program the eval was pushed to, and ``deployment`` must be one of its
        versions: serve refuses another program's deployment, raised as ``ValueError``. A key with
        ``evals:run`` starts it. The run starts ``running`` or ``queued``.
        """
        self._check_active()
        api = _http.ApiClient(self._config.api_key, self._config.endpoints)
        deployment_id = self._deployment_id(deployment)
        return program_evals.run(api, deployment_id, name, self._program_id(program), program)

    def get_eval_run(self, run: Any) -> program_evals.EvalRun:
        """The state of an eval run, from its ``EvalRun`` or id."""
        self._check_active()
        return program_evals.get_run(
            _http.ApiClient(self._config.api_key, self._config.endpoints), getattr(run, "id", run)
        )

    def cancel_eval(self, run: Any) -> program_evals.EvalRun:
        """Cancel an eval run, from its ``EvalRun`` or id.

        A run already cancelled returns cancelled again. A run that already completed or
        failed raises the refusal ``eval_run_settled``, which names its status.
        """
        self._check_active()
        return program_evals.cancel(
            _http.ApiClient(self._config.api_key, self._config.endpoints), getattr(run, "id", run)
        )

    def create_valset(self, program: str, *, name: str | None = None) -> dict[str, Any]:
        """Create a valset owned by ``program``, a program name or ``p_`` id; name auto-assigned when omitted."""
        self._check_active()
        return _valsets.create(
            self._program_id(program), name=name, api_key=self._config.api_key, endpoint=self._config.endpoints
        )

    def list_valsets(self, program: str, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        """The valsets of ``program``, a program name or ``p_`` id, newest first (paged by limit/offset)."""
        self._check_active()
        page = _valsets.list(
            self._program_id(program),
            limit=limit,
            offset=offset,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )
        return page.get("valsets", [])

    def get_valset(self, valset_id: str) -> dict[str, Any]:
        """Fetch one valset with its field shape and current version."""
        self._check_active()
        return _valsets.get(valset_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def list_valset_entries(self, valset_id: str, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        """A valset's active entries (paged by limit/offset)."""
        self._check_active()
        page = _valsets.list_entries(
            valset_id, limit=limit, offset=offset, api_key=self._config.api_key, endpoint=self._config.endpoints
        )
        return page.get("entries", [])

    def create_valset_entry(
        self,
        valset_id: str,
        *,
        expected_outputs: dict[str, Any],
        inputs: dict[str, Any] | None = None,
        from_assessment: str | None = None,
    ) -> dict[str, Any]:
        """Add one entry. Pass exactly one of ``from_assessment`` (the server
        derives inputs from its trace) or ``inputs``."""
        self._check_active()
        return _valsets.create_entry(
            valset_id,
            expected_outputs=expected_outputs,
            inputs=inputs,
            from_assessment=from_assessment,
            api_key=self._config.api_key,
            endpoint=self._config.endpoints,
        )

    def delete_valset_entry(self, entry_id: str) -> dict[str, Any]:
        """Retire an entry (versioned, not a hard delete)."""
        self._check_active()
        return _valsets.delete_entry(entry_id, api_key=self._config.api_key, endpoint=self._config.endpoints)

    def _run_gepa(
        self,
        optimizer: Any,
        student: Any,
        *,
        trainset: Any,
        valset: Any,
        kwargs: dict[str, Any],
        declared_name: str | None = None,
    ) -> Any:
        """Track a GEPA compile on this client's account and suppress the global patch."""
        from . import _gepa_patch

        return self._run_owned_optimization(
            _gepa_patch._run_tracked_compile,
            optimizer,
            student,
            trainset=trainset,
            valset=valset,
            kwargs=kwargs,
            declared_name=declared_name,
        )

    def _run_owned_optimization(
        self,
        run_tracked_compile: Any,
        optimizer: Any,
        student: Any,
        *,
        trainset: Any,
        valset: Any,
        kwargs: dict[str, Any],
        declared_name: str | None = None,
    ) -> Any:
        """Track one compile on this client's account and suppress the global patches.

        ``run_tracked_compile`` is the optimizer's tracked body, such as
        ``_gepa_patch._run_tracked_compile``. A declared name is resolved here, on the
        caller's thread, because the run record is sent synchronously when the run
        starts and must carry its program id then. The record goes without an id when
        the name does not resolve.
        """
        from . import _exporter_pool, _gepa_patch

        client_exporter = _exporter_pool.ensure_exporter_started(self._config)
        run_config = self._config
        if declared_name is not None:
            resolve = getattr(client_exporter, "resolve_program_name", None)
            program_id = resolve(declared_name) if callable(resolve) else None
            run_config = dataclasses.replace(self._config, program_id=program_id)

        def _search() -> Any:
            return optimizer.compile(student, trainset=trainset, valset=valset, **kwargs)

        token = _gepa_patch._client_owns_optimization.set(True)
        try:
            return run_tracked_compile(
                optimizer,
                student,
                trainset=trainset,
                valset=valset,
                run_original=_search,
                client_config=run_config,
                exporter_override=client_exporter,
            )
        finally:
            _gepa_patch._client_owns_optimization.reset(token)
