"""Run deployed DSPy programs through the Cmpnd platform.

Submits one durable run, then waits for its retained output through serve.
``cmpnd.Client.run_deployment`` calls this module with the client's config.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from . import configuration, deployment_runs
from .deployment_metadata import DeploymentArtifactMetadata, DeploymentSignatureResponse
from .lm_settings import LMSettings

if TYPE_CHECKING:
    from dspy.primitives.prediction import Prediction


def deployment_run_id(result_or_error: Any) -> str | None:
    """Return the server-owned run id from a run's prediction or exception.

    The id lives outside the prediction's program output fields. A failure
    before serve accepted a run, including an uncertain submission, has no run
    id and returns ``None``.
    """
    return getattr(result_or_error, "_cmpnd_deployment_run_id", None)


def get_trace_id(result_or_error: Any) -> str | None:
    """Return the root trace id serve named for a run's prediction or exception.

    The id lives outside the prediction's program output fields. A run that
    stored no trace, a server that names none, and a failure before serve
    accepted a run all return ``None``.
    """
    return getattr(result_or_error, "_cmpnd_deployment_trace_id", None)


def _settled_trace_id(settled: dict[str, Any]) -> str | None:
    trace_id = settled.get("trace_id")
    return trace_id if isinstance(trace_id, str) and trace_id else None


def _with_run_id(error: Exception, run_id: str | None) -> Exception:
    error._cmpnd_deployment_run_id = run_id  # pyright: ignore[reportAttributeAccessIssue]
    return error


class RunFailed(RuntimeError):
    """An accepted run failed. ``error`` and ``result`` retain serve's answer.

    ``run_id`` identifies the accepted run and ``trace_id`` its root trace, when
    serve named one. ``execution_status`` is the stored execution status, when
    present. It is independent of the HTTP response that delivered the result.
    """

    def __init__(self, run_id: str, result: dict[str, Any], *, trace_id: str | None = None):
        self.run_id = run_id
        self.trace_id = trace_id
        self.result = result
        self.error = result.get("error")
        self.execution_status = _nonnegative_int(result.get("execution_status"))
        self._cmpnd_deployment_run_id = run_id
        self._cmpnd_deployment_trace_id = trace_id
        detail = self.error.get("message") if isinstance(self.error, dict) else self.error
        detail = str(detail).strip()[:2000] if detail else ""
        outcome = "was cancelled" if isinstance(self, RunCancelled) else "failed"
        super().__init__(f"Deployment run {run_id} {outcome}" + (f": {detail}" if detail else ""))


class RunCancelled(RunFailed):
    """An accepted run was cancelled. It carries the same evidence as RunFailed."""


class RetryableProviderError(RunFailed):
    """A provider failure the platform identified as safe to retry.

    ``provider_status`` is absent when the provider failed before returning an HTTP
    response, such as on a connection failure or timeout.
    """

    def __init__(
        self,
        run_id: str,
        result: dict[str, Any],
        *,
        trace_id: str | None,
        provider_status: int | None,
        attempts: int | None,
        retry_after: int | None,
    ) -> None:
        super().__init__(run_id, result, trace_id=trace_id)
        self.provider_status = provider_status
        self.attempts = attempts
        self.retry_after = retry_after


def _nonnegative_int(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _retryable_provider_failure(
    body: dict[str, Any],
) -> tuple[int | None, int | None, int | None] | None:
    if body.get("retryable") is not True:
        return None
    failure = body.get("failure")
    if not isinstance(failure, dict) or failure.get("domain") != "provider":
        return None
    provider_status = _nonnegative_int(failure.get("upstream_status"))
    return (
        provider_status,
        _nonnegative_int(failure.get("attempts")),
        _nonnegative_int(body.get("retry_after")),
    )


class DeployedProgram:
    """A DSPy program deployed to the platform.

    Returned by ``cmpnd.Client.deploy_program()``. Run it through the client, with the
    same keyword arguments you would pass to the original DSPy module::

        deployed = client.deploy_program(cmpnd.Program("qa", module=dspy.Predict("question -> answer"), lm=lm))
        result = client.run_deployment(deployed, question="What is 2+2?")
        print(result.answer)  # "4"

    The deployment ID is available as ``.deployment_id``, and ``str()`` returns it.
    Calling the object directly raises ``TypeError``, because a run needs a client's
    account.
    """

    def __init__(
        self,
        deployment_id: str,
        input_fields: list[str] | None = None,
        output_fields: list[str] | None = None,
        signature_name: str | None = None,
        module_class: str | None = None,
        input_field_types: list[str] | None = None,
        output_field_types: list[str] | None = None,
        endpoint: str | None = None,
        score: float | None = None,
        deployment_signature: DeploymentSignatureResponse | None = None,
        optimization_run_id: str | None = None,
        interface: dict[str, Any] | None = None,
        lm_settings: LMSettings | None = None,
    ) -> None:
        self.deployment_id = deployment_id
        #: The LM settings serve resolved for this version, per binding, with the layers they
        #: came from. None from a server that reports none.
        self.lm_settings = lm_settings
        #: What the server reported about this version's public interface: ``status``
        #: (``known``, ``unknown`` or ``unavailable``) and, unless known, the ``reason``
        #: and a ``detail`` saying what to change. None from a server that reports none.
        self.interface = interface
        #: The optimization run that produced this program, when it is a run's result.
        #: ``cmpnd.Client.continue_optimization`` takes such a program in place of a run id.
        self.optimization_run_id = optimization_run_id
        self.deployment_signature = deployment_signature
        self.artifact_metadata: DeploymentArtifactMetadata | None = None
        self.metadata_unavailable_reason: str | None = None
        if deployment_signature is not None:
            if deployment_signature.deployment_id != deployment_id:
                raise ValueError(
                    f"deployment signature belongs to {deployment_signature.deployment_id}, not {deployment_id}"
                )
            self.artifact_metadata = deployment_signature.metadata
            self.metadata_unavailable_reason = deployment_signature.reason
            recorded = deployment_signature.metadata.interface if deployment_signature.metadata is not None else None
            if recorded is not None and recorded.status == "known":
                inputs = recorded.inputs or ()
                outputs = recorded.outputs or ()
                self.input_fields = [field.name for field in inputs]
                self.input_field_types = [field.annotation for field in inputs]
                # Open outputs name no fields, which is not the same claim as "no outputs".
                if recorded.has_open_outputs:
                    self.output_fields = None
                    self.output_field_types = None
                else:
                    self.output_fields = [field.name for field in outputs]
                    self.output_field_types = [field.annotation for field in outputs]
                self.signature_name = recorded.signature_name
            else:
                self.input_fields = None
                self.output_fields = None
                self.input_field_types = None
                self.output_field_types = None
                self.signature_name = None
            self.module_class = (
                deployment_signature.metadata.module.class_name
                if deployment_signature.metadata is not None and deployment_signature.metadata.module is not None
                else None
            )
        else:
            self.input_fields = list(input_fields) if input_fields is not None else None
            self.output_fields = list(output_fields) if output_fields is not None else None
            self.signature_name = signature_name
            self.module_class = module_class
            self.input_field_types = list(input_field_types) if input_field_types is not None else None
            self.output_field_types = list(output_field_types) if output_field_types is not None else None
        self.endpoint = endpoint
        # The program's score on the optimize valset, or None if it was never
        # evaluated (every deploy_program()-born program; populated by optimize_deployment()).
        self.score = score

        self.__doc__ = self._build_docstring()

    def _build_docstring(self) -> str:
        parts = []
        if self.input_fields is not None and self.output_fields is not None:
            inputs = _format_fields(self.input_fields, self.input_field_types or [])
            outputs = _format_fields(self.output_fields, self.output_field_types or [])
            parts.append(f"{inputs} -> {outputs}")
        if self.endpoint:
            parts.append(f"{self.endpoint}/deployments/{self.deployment_id}")
        else:
            parts.append(f"Deployment ID: {self.deployment_id}")
        return "\n".join(parts)

    def __call__(self, *_args: object, **_inputs: object) -> None:
        raise TypeError(
            "a cmpnd.DeployedProgram is not callable: run it with "
            f"cmpnd.Client().run_deployment({self.deployment_id!r}, ...)."
        )

    def __str__(self) -> str:
        return self.deployment_id

    def __repr__(self) -> str:
        return f"DeployedProgram({self.deployment_id!r})"


def _format_fields(names: list[str], types: list[str]) -> str:
    """Format field names with optional types, e.g. 'question: str, context: str'."""
    if types and len(types) == len(names):
        return ", ".join(f"{n}: {t}" for n, t in zip(names, types))
    return ", ".join(names)


def run_deployment(
    deployment_id: Any,
    inputs: dict[str, Any],
    *,
    config: configuration.Config,
    timeout: float | None = 30,
    metadata: dict[str, str] | None = None,
    tags: dict[str, str] | None = None,
    labels: dict[str, str | list[str]] | None = None,
    program_name: str | None = None,
    lm: dict[str, Any] | None = None,
) -> Prediction:
    """Submit one durable run on ``config``'s account and wait for its program output.

    ``cmpnd.Client.run_deployment`` calls this, and documents the arguments and
    errors. ``program_name`` is the wire name of the client's ``entrypoint``.
    """
    from dspy.primitives.prediction import Prediction

    body = deployment_runs.run_request_body(
        inputs, program_name=program_name, lm=lm, metadata=metadata, tags=tags, labels=labels
    )
    deadline = deployment_runs._deadline(timeout)
    dep_id, path = deployment_runs.run_target(deployment_id, config, deadline)
    run_id: str | None = None
    try:
        with deployment_runs.client_for(config) as client:
            accepted = client.submit(dep_id, body, deadline, wait=True, path=path)
            accepted_id: str = accepted["deployment_run_id"]
            run_id = accepted_id
            settled = client.wait(accepted_id, deadline, accepted)
    except KeyboardInterrupt:
        deployment_runs.report_interrupt(dep_id, run_id)
        raise

    settled_id: str = settled["deployment_run_id"]
    trace_id = _settled_trace_id(settled)
    result = settled["result"]
    if settled["status"] == "failed":
        _raise_stored_failure(settled_id, result, trace_id)
    if not isinstance(result, dict) or "output" not in result:
        raise _with_run_id(RuntimeError("Deployment run result has no program output"), settled_id)
    output = result["output"]
    prediction = Prediction(**output) if isinstance(output, dict) else Prediction(**{"output": output})
    setattr(prediction, "_cmpnd_deployment_run_id", settled_id)
    setattr(prediction, "_cmpnd_deployment_trace_id", trace_id)
    return prediction


def _raise_stored_failure(run_id: str, result: object, trace_id: str | None) -> None:
    if not isinstance(result, dict):
        raise _with_run_id(RuntimeError("Deployment run failure has no retained error"), run_id)
    error = result.get("error")
    if isinstance(error, dict) and error.get("type") in {"cancelled", "canceled", "RunCancelled"}:
        raise RunCancelled(run_id, result, trace_id=trace_id)
    provider_failure = _retryable_provider_failure(result)
    if provider_failure is not None:
        provider_status, attempts, retry_after = provider_failure
        raise RetryableProviderError(
            run_id,
            result,
            trace_id=trace_id,
            provider_status=provider_status,
            attempts=attempts,
            retry_after=retry_after,
        )
    raise RunFailed(run_id, result, trace_id=trace_id)
