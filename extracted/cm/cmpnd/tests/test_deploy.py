"""Tests for cmpnd.deployment: package a module, create its deployment, upload it and poll it."""

import types
from contextlib import contextmanager
from typing import Annotated, Any
from unittest import mock

import httpx
import pytest
from pydantic import Field

from tests._fake_clock import FakeClock

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import _http, deployment  # noqa: E402
from tests._deployment_signature_helpers import available_signature, known_metadata  # noqa: E402


@pytest.fixture(autouse=True)
def _configure_sdk():
    """Set up SDK config for all tests."""
    cmpnd.configuration._configure("ct_test_key", "http://localhost:3000", None, "p_0123456789Ab")
    yield
    cmpnd.configuration._config = None


def _deploy_module(module, metric=None, timeout=300, metadata=None, credential_name=None):
    """Deploy ``module`` on the configured account, as ``cmpnd.Client.deploy_program`` deploys a program's module."""
    config = cmpnd.configuration.require_config()
    return deployment.deploy_module_under(
        module,
        metric,
        timeout,
        metadata,
        deployment.declared_program_id(None, config),
        config,
        credential_name=credential_name,
    )


@pytest.fixture
def mock_httpx():
    """Stand in for the clients ``cmpnd.deployment`` builds. ``mock_httpx.Client`` is
    its ``_http.new_client``, the one factory those clients come from; the rest of
    ``_http``, and every other module's clients, stay real."""
    new_client = mock.create_autospec(_http.new_client)
    stand_in = types.SimpleNamespace(**{**vars(_http), "new_client": new_client})
    with mock.patch.object(deployment, "_http", stand_in):
        yield mock.NonCallableMagicMock(Client=new_client)


class TestDeploy:
    def _setup_mocks(
        self,
        mock_httpx,
        status_sequence=None,
        signature_response=None,
        signature_status_code=200,
    ):
        """Set up mock client with standard responses."""
        client = mock.MagicMock()
        mock_httpx.Client.return_value.__enter__ = mock.MagicMock(return_value=client)
        mock_httpx.Client.return_value.__exit__ = mock.MagicMock(return_value=False)

        # POST /api/v1/deployments response
        create_response = mock.MagicMock()
        create_response.status_code = 201
        create_response.json.return_value = {
            "deployment_id": "dep-123",
            "deploy_program_id": "prog-456",
            "upload_url": "https://s3.amazonaws.com/bucket/uploads/prog-456/data.zip?sig=x",
            "upload_method": "PUT",
            "source_format": "authored",
        }
        create_response.raise_for_status = mock.MagicMock()

        # Upload slot response
        upload_response = mock.MagicMock()
        upload_response.status_code = 200
        upload_response.raise_for_status = mock.MagicMock()

        # GET /api/v1/deployments/:id responses (poll sequence)
        if status_sequence is None:
            status_sequence = [
                {"deployment_id": "dep-123", "status": "parsing"},
                {"deployment_id": "dep-123", "status": "ready", "litellm_model": "groq/llama-3.1-8b-instant"},
            ]

        poll_responses = []
        for data in status_sequence:
            resp = mock.MagicMock()
            resp.status_code = 200
            resp.json.return_value = data
            resp.raise_for_status = mock.MagicMock()
            poll_responses.append(resp)

        if signature_response is None:
            signature_response = available_signature("dep-123")
        signature = mock.MagicMock()
        signature.status_code = signature_status_code
        signature.is_success = signature_status_code < 400
        signature.text = '{"error":"route not found"}' if signature_status_code == 404 else ""
        signature.json.return_value = signature_response
        signature.raise_for_status = mock.MagicMock()

        # Wire up: POST = create; PUT = upload slot; GET = polls.
        client.post.side_effect = [create_response]
        client.put.side_effect = [upload_response]
        client.get.side_effect = [*poll_responses, signature]

        return client

    def test_returns_deployed_program(self, mock_httpx):
        self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2, 4]  # start, poll1, poll2
            mock_time.sleep = mock.MagicMock()

            result = _deploy_module(dspy.Predict("question -> answer"))

        from cmpnd import execution

        assert isinstance(result, execution.DeployedProgram)
        assert result.deployment_id == "dep-123"
        assert str(result) == "dep-123"
        assert result.input_fields == ["question"]

    def test_returned_program_uses_server_metadata_when_local_signature_disagrees(self, mock_httpx):
        metadata = known_metadata(inputs=[{"name": "server_input", "annotation": "int", "schema": {"type": "integer"}}])
        self._setup_mocks(mock_httpx, signature_response=available_signature("dep-123", metadata=metadata))

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2, 4]
            mock_time.sleep = mock.MagicMock()
            result = _deploy_module(dspy.Predict("local_input -> local_output"))

        assert result.input_fields == ["server_input"]
        assert result.output_fields == ["answer"]

    def test_unavailable_metadata_does_not_discard_successful_deploy(self, mock_httpx):
        self._setup_mocks(
            mock_httpx,
            signature_response={
                "status": "unavailable",
                "deployment_id": "dep-123",
                "litellm_model": None,
                "reason": "not_inspected",
            },
        )

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2, 4]
            mock_time.sleep = mock.MagicMock()
            result = _deploy_module(dspy.Predict("question -> answer"))

        assert result.deployment_id == "dep-123"
        assert result.input_fields is None
        assert result.metadata_unavailable_reason == "not_inspected"

    def test_old_server_404_does_not_restore_local_interface_or_discard_deploy(self, mock_httpx):
        client = self._setup_mocks(mock_httpx, signature_status_code=404)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2, 4]
            mock_time.sleep = mock.MagicMock()
            result = _deploy_module(dspy.Predict("question -> answer"))

        assert result.deployment_id == "dep-123"
        assert result.input_fields is None
        assert result.deployment_signature is None
        assert all("/api/v1/signatures/" not in call.args[0] for call in client.get.call_args_list)

    def test_posts_to_rails_api(self, mock_httpx):
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        # First POST = create deployment
        create_call = client.post.call_args_list[0]
        assert "/api/v1/deployments" in create_call.args[0]

    def test_puts_zip_to_upload_slot(self, mock_httpx):
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        # One PUT of the raw ZIP to the upload slot.
        client.post.assert_called_once()
        upload_call = client.put.call_args
        assert "s3.amazonaws.com" in upload_call.args[0]
        assert upload_call.kwargs["content"]  # raw ZIP bytes, not a multipart form
        assert upload_call.kwargs["headers"]["Content-Type"] == "application/zip"

    def test_declares_content_length_on_create(self, mock_httpx):
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        # The create body declares the ZIP length for the size cap.
        create_call = client.post.call_args_list[0]
        body = create_call.kwargs["json"]
        assert isinstance(body["declared_content_length"], int)
        assert body["declared_content_length"] > 0

    def test_metadata_in_create_body(self, mock_httpx):
        # CMP-293: deploy(metadata=...) rides as a top-level body key.
        client = self._setup_mocks(mock_httpx)
        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()
            _deploy_module(
                dspy.Predict("question -> answer"),
                metadata={"checkpoint_id": "ckpt_42", "step": 1280},
            )
        body = client.post.call_args_list[0].kwargs["json"]
        assert body["metadata"] == {"checkpoint_id": "ckpt_42", "step": 1280}

    def test_metadata_omitted_when_none(self, mock_httpx):
        client = self._setup_mocks(mock_httpx)
        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()
            _deploy_module(dspy.Predict("question -> answer"))
        body = client.post.call_args_list[0].kwargs["json"]
        assert "metadata" not in body

    def test_metadata_scrubbed_of_unstorable_code_points(self, mock_httpx):
        # The blob lands in a jsonb column, which cannot hold U+0000 or a lone
        # surrogate — so a caller's checkpoint label carrying one must not turn
        # the whole deploy into a server rejection. Built with chr(...) so the
        # code points are real rather than escape text.
        client = self._setup_mocks(mock_httpx)
        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()
            _deploy_module(
                dspy.Predict("question -> answer"),
                metadata={"ckpt" + chr(0): "step" + chr(0xD800), "step": 7},
            )
        body = client.post.call_args_list[0].kwargs["json"]
        assert body["metadata"] == {"ckpt": "step", "step": 7}

    def test_metadata_rejects_non_dict(self):
        with pytest.raises(TypeError):
            deployment._prepare_deploy_metadata([1, 2, 3])

    def test_metadata_rejects_non_string_keys(self):
        with pytest.raises(TypeError):
            deployment._prepare_deploy_metadata({1: "a"})

    def test_metadata_rejects_non_serializable(self):
        with pytest.raises(TypeError):
            deployment._prepare_deploy_metadata({"f": object()})

    def test_metadata_rejects_oversized(self):
        with pytest.raises(ValueError):
            deployment._prepare_deploy_metadata({"blob": "x" * (64 * 1024)})

    def test_polls_until_ready(self, mock_httpx):
        client = self._setup_mocks(
            mock_httpx,
            status_sequence=[
                {"deployment_id": "dep-123", "status": "pending"},
                {"deployment_id": "dep-123", "status": "parsing"},
                {"deployment_id": "dep-123", "status": "ready", "litellm_model": "groq/llama"},
            ],
        )

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2, 4, 6]
            mock_time.sleep = mock.MagicMock()

            result = _deploy_module(dspy.Predict("question -> answer"))

        assert str(result) == "dep-123"
        assert client.get.call_count == 4
        assert client.get.call_args_list[-1].args[0].endswith("/api/v1/deployments/dep-123/signature")

    def test_5xx_on_create_raises_actionable_runtime_error(self, mock_httpx):
        """A server 500 (e.g. database unreachable) used to surface as a
        raw httpx.HTTPStatusError traceback at the user. Now the SDK
        wraps it as a RuntimeError that names the action and includes the
        response body so the caller has something to act on."""
        client = mock.MagicMock()
        mock_httpx.Client.return_value.__enter__ = mock.MagicMock(return_value=client)
        mock_httpx.Client.return_value.__exit__ = mock.MagicMock(return_value=False)

        err_resp = mock.MagicMock()
        err_resp.is_success = False
        err_resp.status_code = 500
        err_resp.text = '{"error":"PG::ConnectionBad: connection refused"}'
        client.post.return_value = err_resp

        with pytest.raises(RuntimeError, match="server error 500") as exc_info:
            _deploy_module(dspy.Predict("question -> answer"))
        msg = str(exc_info.value)
        assert "create deployment" in msg
        # Body excerpt is the actionable part — hands the operator a
        # concrete error string to grep their logs for.
        assert "PG::ConnectionBad" in msg

    def test_raises_on_failed(self, mock_httpx):
        self._setup_mocks(
            mock_httpx,
            status_sequence=[
                {"deployment_id": "dep-123", "status": "failed"},
            ],
        )

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            with pytest.raises(RuntimeError, match="failed"):
                _deploy_module(dspy.Predict("question -> answer"))

    def test_failed_carries_phase_templated_reason(self, mock_httpx):
        """Rails synthesizes failure_reason from a constant template using
        only the parser's phase (the wire payload is constant-only by
        design — see DeployService and parser_handler). The SDK exposes
        both fields on the exception object so callers can branch on them
        without parsing the message."""
        self._setup_mocks(
            mock_httpx,
            status_sequence=[
                {
                    "deployment_id": "dep-123",
                    "status": "failed",
                    "failure_reason": "Parser failed during 'unpack_zip'",
                    "failure_phase": "unpack_zip",
                },
            ],
        )

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            with pytest.raises(deployment.DeployFailed) as exc_info:
                _deploy_module(dspy.Predict("question -> answer"))

        exc = exc_info.value
        assert exc.deployment_id == "dep-123"
        assert exc.failure_reason == "Parser failed during 'unpack_zip'"
        assert exc.failure_phase == "unpack_zip"
        # Message includes the actionable bits.
        assert "unpack_zip" in str(exc)
        # Still RuntimeError-compatible for legacy callers.
        assert isinstance(exc, RuntimeError)

    def test_failed_without_structured_reason_falls_back_cleanly(self, mock_httpx):
        """Pre-gap-2.3 deployments / older Rails versions return only
        ``status: failed`` with no failure_reason. Don't crash; surface a
        message that points the user at `cmpnd inspect`."""
        self._setup_mocks(
            mock_httpx,
            status_sequence=[
                {"deployment_id": "dep-123", "status": "failed"},
            ],
        )

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            with pytest.raises(deployment.DeployFailed) as exc_info:
                _deploy_module(dspy.Predict("question -> answer"))

        exc = exc_info.value
        assert exc.failure_reason is None
        assert exc.failure_phase is None
        assert "cmpnd inspect dep-123" in str(exc)

    def test_raises_on_timeout(self, mock_httpx):
        self._setup_mocks(
            mock_httpx,
            status_sequence=[
                {"deployment_id": "dep-123", "status": "parsing"},
            ]
            * 20,
        )

        with mock.patch.object(deployment, "time") as mock_time:
            # Simulate time advancing past timeout
            mock_time.time.side_effect = [0, 0] + [301 + i for i in range(20)]
            mock_time.sleep = mock.MagicMock()

            with pytest.raises(TimeoutError):
                _deploy_module(dspy.Predict("question -> answer"), timeout=300)

    def test_sends_api_key_header(self, mock_httpx):
        """Verify X-API-Key header is sent to Rails in per-request headers."""
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        # API key should be in the headers of the create POST (first post call)
        create_call = client.post.call_args_list[0]
        assert "ct_test_key" in str(create_call)

    def test_sends_no_program_signature_hash(self, mock_httpx):
        # A deployment names its program by id alone.
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        create_call = client.post.call_args_list[0]
        body = create_call.kwargs.get("json", {})
        assert "program_signature_hash" not in body

    def test_sends_the_programs_signature(self, mock_httpx):
        # A program's signature is known the moment the module is packaged, and the
        # create body is where the platform learns it — so a deployed program can
        # say what a caller must send it before it has ever run. The server reads
        # these three by these exact names; a rename here lands on a JSON decoder
        # that drops what it does not recognize, with no error on either side.
        client = self._setup_mocks(mock_httpx)

        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()

            _deploy_module(dspy.Predict("question -> answer"))

        body = client.post.call_args_list[0].kwargs["json"]
        assert body["signature_name"] == "question -> answer"
        assert body["input_fields"] == ["question"]
        assert body["output_fields"] == ["answer"]


class TestNoKeyLeavesTheLaptop:
    """A deploy sends no provider key, whatever the LM holds or the environment carries.

    A hosted run spends only a credential the organization sealed. The deploy names one
    with ``provider=`` or falls to the organization's default, and the body carries the
    model and never a key or the LM's ``api_base``: a hosted call goes to the
    credential's address."""

    def _deploy_with_lm(self, mock_httpx, lm, **kwargs):
        client = TestDeploy()._setup_mocks(mock_httpx)
        with mock.patch.object(deployment, "time") as mock_time:
            mock_time.time.side_effect = [0, 0, 2]
            mock_time.sleep = mock.MagicMock()
            with dspy.context(lm=lm):
                _deploy_module(dspy.Predict("question -> answer"), **kwargs)
        return client.post.call_args_list[0].kwargs.get("json", {})

    def test_a_key_on_the_lm_is_not_sent_and_the_sdk_says_so(self, mock_httpx, caplog):
        lm = dspy.LM("openai/gpt-4o-mini", api_key="sk-explicit", api_base="https://example.invalid/v1")
        with caplog.at_level("WARNING", logger="cmpnd.deployment"):
            body = self._deploy_with_lm(mock_httpx, lm)
        assert body["lm"]["model"] == "openai/gpt-4o-mini"
        serialized = str(body)
        assert "sk-explicit" not in serialized
        assert "example.invalid" not in serialized
        assert not {"lm_api_key", "lm_api_host"} & set(body)
        [said] = [r.message for r in caplog.records if "was not sent" in r.message]
        assert "api_key" in said
        assert "sk-explicit" not in said

    def test_env_openai_key_is_not_harvested(self, mock_httpx):
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": "sk-from-env"}, clear=False):
            body = self._deploy_with_lm(mock_httpx, dspy.LM("openai/gpt-4o-mini"))
        assert "sk-from-env" not in str(body)

    def test_aws_credentials_are_never_forwarded(self, mock_httpx):
        aws_env = {
            "AWS_ACCESS_KEY_ID": "AKIAEXAMPLE",
            "AWS_SECRET_ACCESS_KEY": "super-secret-aws-key",
            "AWS_SESSION_TOKEN": "temporary-session-token",
        }
        with mock.patch.dict("os.environ", aws_env, clear=False):
            body = self._deploy_with_lm(mock_httpx, dspy.LM("bedrock/anthropic.claude-3-sonnet-20240229-v1:0"))
        serialized = str(body)
        assert "super-secret-aws-key" not in serialized
        assert "temporary-session-token" not in serialized

    def test_the_run_credential_travels_by_name(self, mock_httpx):
        body = self._deploy_with_lm(mock_httpx, dspy.LM("openai/deepseek-4.1-flash"), credential_name="luna-exec")
        assert body["credential"] == "luna-exec"

    def test_no_credential_sends_none_and_the_org_default_applies(self, mock_httpx):
        body = self._deploy_with_lm(mock_httpx, dspy.LM("openai/gpt-4o-mini"))
        assert "credential" not in body

    def test_a_credential_named_by_a_string_is_refused_before_anything_is_sent(self, mock_httpx):
        client = TestDeploy()._setup_mocks(mock_httpx)
        program = cmpnd.Program(
            "capital-qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-4o-mini")
        )
        sdk = cmpnd.Client(api_key="ct_test", endpoint="https://api.example.invalid")
        with pytest.raises(TypeError, match=r"provider=client\.get_provider\('luna-exec'\)"):
            sdk.deploy_program(program, provider="luna-exec")  # pyright: ignore[reportArgumentType] -- the refusal under test
        client.post.assert_not_called()

    def test_the_lm_at_deploy_time_wins_over_the_ambient_one(self, mock_httpx):
        """A process can call one model and deploy a program that calls another. The
        scoped LM is what the deployment names; the ambient one must not leak into it."""
        dspy.configure(lm=dspy.LM("bedrock/us.meta.llama3-3-70b-instruct-v1:0"))
        try:
            body = self._deploy_with_lm(mock_httpx, dspy.LM("bedrock/openai.gpt-oss-120b-1:0"))
        finally:
            dspy.settings.configure(lm=None)
        assert body["lm"]["model"] == "bedrock/openai.gpt-oss-120b-1:0"

    def test_server_warnings_are_surfaced(self, mock_httpx, caplog):
        """The server attaches non-fatal deploy warnings; the SDK relays them via logging."""
        client = TestDeploy()._setup_mocks(mock_httpx)
        create_resp = mock.MagicMock()
        create_resp.status_code = 201
        create_resp.json.return_value = {
            "deployment_id": "dep-123",
            "deploy_program_id": "prog-456",
            "upload_url": "https://s3.amazonaws.com/bucket/uploads/prog-456/data.zip?sig=x",
            "upload_method": "PUT",
            "source_format": "authored",
            "warnings": ["No provider credential for this deployment. Execute will fail until configured."],
        }
        create_resp.raise_for_status = mock.MagicMock()
        client.post.side_effect = [create_resp]
        with caplog.at_level("WARNING", logger="cmpnd.deployment"):
            with mock.patch.object(deployment, "time") as mock_time:
                mock_time.time.side_effect = [0, 0, 2]
                mock_time.sleep = mock.MagicMock()
                _deploy_module(dspy.Predict("question -> answer"))
        assert any("No provider credential" in r.message for r in caplog.records)


# --- transient tolerance: a blip must not destroy a healthy deploy ---
#
# These drive deploy() over a *real* httpx client whose transport is scripted,
# rather than the mocked-httpx harness above. That is what lets them raise
# genuine transport failures at a chosen step and read back the per-request
# timeouts deploy() actually sent — neither of which a MagicMock client can say
# anything true about.

_UPLOAD_URL = "https://uploads.example.invalid/slot/prog-456.zip"

_CREATE_BODY = {
    "deployment_id": "dep-123",
    "deploy_program_id": "prog-456",
    "upload_url": _UPLOAD_URL,
    "upload_method": "PUT",
    # A deploy from Python uploads an authored bundle too, and uploads only once serve
    # confirms the format.
    "source_format": "authored",
}


# How long serve holds a deploy's source upload while a worker loads its kernel
# (deploymentsapi.kernelLoadWaitMax).
_SERVE_KERNEL_LOAD_WAIT_SECONDS = 180


class _Script:
    """A scripted platform: one queue of answers per HTTP method.

    An entry is either an ``httpx.Response`` to return or an exception to raise
    (a transport failure — no answer at all). The last entry of a queue repeats,
    so "every poll times out" is one entry rather than a guessed count.
    """

    def __init__(self, *, post=None, put=None, get=None):
        self._queues = {
            "POST": list(post or [httpx.Response(201, json=_CREATE_BODY)]),
            "PUT": list(put or [httpx.Response(200)]),
            "GET": list(
                get
                or [
                    httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"}),
                    httpx.Response(200, json=available_signature("dep-123")),
                ]
            ),
        }
        self.requests: list[httpx.Request] = []

    def count(self, method: str) -> int:
        return sum(1 for r in self.requests if r.method == method)

    def sent(self, method: str) -> list[httpx.Request]:
        return [r for r in self.requests if r.method == method]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        request.read()  # materialize the body so assertions can read it back
        self.requests.append(request)
        queue = self._queues[request.method]
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, BaseException):
            raise answer
        return answer


@contextmanager
def _platform(script: _Script):
    """Run deploy() against ``script`` on a virtual clock.

    The clock makes the poll interval and every backoff free: sleeping advances
    it instead of blocking, so the elapsed-seconds bounds (the caller's timeout,
    the retry budget) are exercised for real at no wall-clock cost.
    """
    build_client = httpx.Client

    def _client(**kwargs):
        return build_client(transport=httpx.MockTransport(script), **kwargs)

    clock = FakeClock()
    with mock.patch.object(httpx, "Client", _client), mock.patch.object(deployment, "time", clock):
        yield clock


def _deploy(script: _Script, **kwargs):
    with _platform(script):
        return _deploy_module(dspy.Predict("question -> answer"), **kwargs)


def _deploy_authored(script: _Script):
    with _platform(script):
        return deployment.deploy_bundle(
            b"authored-zip", deployment.authored.ProgramFacts.minimal(), config=cmpnd.configuration.require_config()
        )


class TestAuthoredSourceNegotiation:
    def test_predict_with_durable_output_imports_before_upload(self):
        class Report(dspy.Signature):
            title: str = dspy.InputField()
            page: Annotated[str, cmpnd.preview.Durable, Field(json_schema_extra={"contentMediaType": "text/html"})] = (
                dspy.OutputField()
            )

        script = _Script()
        with _platform(script):
            _deploy_module(dspy.Predict(Report))
        assert script.count("PUT") == 1

    def test_declares_authored_source_and_uploads_only_after_serve_confirms_it(self):
        script = _Script(post=[httpx.Response(201, json=_CREATE_BODY)])

        result = _deploy_authored(script)

        assert str(result) == "dep-123"
        assert script.sent("POST")[0].read().find(b'"source_format":"authored"') >= 0
        assert script.count("PUT") == 1

    def test_refuses_before_upload_when_serve_does_not_confirm_authored_source(self):
        unconfirmed = {name: value for name, value in _CREATE_BODY.items() if name != "source_format"}
        script = _Script(post=[httpx.Response(201, json=unconfirmed)])

        with pytest.raises(RuntimeError, match=r"dep-123.*created.*source.*not uploaded"):
            _deploy_authored(script)

        assert script.count("PUT") == 0


class TestUploadAuthentication:
    """Serve authenticates its upload route with the API key, and the
    SDK sends the key on the upload PUT only to the configured endpoint's origin."""

    def test_upload_to_the_endpoint_carries_the_api_key(self):
        own_slot = "http://localhost:3000/api/v1/deployments/dep-123/source"
        script = _Script(post=[httpx.Response(201, json={**_CREATE_BODY, "upload_url": own_slot})])

        _deploy(script)

        (upload,) = script.sent("PUT")
        assert str(upload.url) == own_slot
        assert upload.headers["X-API-Key"] == "ct_test_key"
        assert upload.headers["Content-Type"] == "application/zip"

    def test_upload_to_another_origin_carries_no_api_key(self):
        script = _Script()

        _deploy(script)

        (upload,) = script.sent("PUT")
        assert str(upload.url) == _UPLOAD_URL
        assert "X-API-Key" not in upload.headers
        assert upload.headers["Content-Type"] == "application/zip"

    def test_a_retried_upload_keeps_the_api_key(self):
        own_slot = "http://localhost:3000/api/v1/deployments/dep-123/source"
        script = _Script(
            post=[httpx.Response(201, json={**_CREATE_BODY, "upload_url": own_slot})],
            put=[httpx.ConnectError("reset by peer"), httpx.Response(200)],
        )

        _deploy(script)

        uploads = script.sent("PUT")
        assert len(uploads) == 2
        assert all(u.headers["X-API-Key"] == "ct_test_key" for u in uploads)


class TestCreateResilience:
    """The create POST mints a deployment row, so what it may re-send is
    narrow: only a failure that proves the request never reached the server."""

    def test_re_sent_when_the_connection_was_never_established(self):
        script = _Script(post=[httpx.ConnectError("no route to host"), httpx.Response(201, json=_CREATE_BODY)])
        result = _deploy(script)
        assert str(result) == "dep-123"
        assert script.count("POST") == 2

    def test_not_re_sent_after_a_read_timeout(self):
        # The bytes went out and the answer was lost: the server may well have
        # created the deployment, and a re-send is how one deploy becomes two.
        script = _Script(post=[httpx.ReadTimeout("timed out")])
        with pytest.raises(RuntimeError) as exc_info:
            _deploy(script)
        assert script.count("POST") == 1
        assert "create deployment" in str(exc_info.value)

    def test_not_re_sent_after_a_5xx(self):
        # A 5xx is the server having answered; it may still have committed the
        # row before failing, so the same duplicate risk applies.
        script = _Script(post=[httpx.Response(503, json={"error": "overloaded", "retryable": True})])
        with pytest.raises(RuntimeError):
            _deploy(script)
        assert script.count("POST") == 1

    def test_shows_the_message_of_a_credential_refusal(self):
        # Serve answers a credential it cannot resolve in the envelope, and the
        # error shows its message alone.
        refusal = {
            "error": "The organization holds no model credential named anthropic.",
            "error_code": "no_credential",
        }
        script = _Script(post=[httpx.Response(422, json=refusal)])
        with pytest.raises(RuntimeError) as exc_info:
            _deploy(script)
        assert "HTTP 422" in str(exc_info.value)
        assert "no model credential named anthropic" in str(exc_info.value)
        assert "Body:" not in str(exc_info.value)
        assert script.count("POST") == 1

    def test_a_credential_service_outage_is_not_re_sent(self):
        # credential_service_unavailable is a 503 that sends no retryable flag, and
        # the create mints a row, so the client does not re-send it.
        refusal = {"error": "The credential service could not be read.", "error_code": "credential_service_unavailable"}
        script = _Script(post=[httpx.Response(503, json=refusal)])
        with pytest.raises(RuntimeError, match="server error 503"):
            _deploy(script)
        assert script.count("POST") == 1

    def test_gets_a_longer_read_budget_than_the_retryable_steps(self):
        # Create cannot be retried out of a slow answer, so waiting is its only
        # tolerance — while connect stays short everywhere, because a connect
        # failure is exactly what it *may* re-send.
        script = _Script()
        _deploy(script)
        create = script.sent("POST")[0].extensions["timeout"]
        poll = script.sent("GET")[0].extensions["timeout"]
        assert create["read"] > poll["read"]
        assert create["connect"] == poll["connect"] < poll["read"]


class TestUploadResilience:
    """The PUT writes fixed bytes to a slot whose key is already pinned, so a
    re-send overwrites the same object — idempotent by construction."""

    def test_rides_through_a_transient_answer_and_a_blip(self):
        script = _Script(
            put=[httpx.Response(503), httpx.ConnectError("reset"), httpx.ReadTimeout("timed out"), httpx.Response(200)]
        )
        result = _deploy(script)
        assert str(result) == "dep-123"
        assert script.count("PUT") == 4
        bodies = {bytes(r.content) for r in script.sent("PUT")}
        assert len(bodies) == 1  # the same ZIP every time, to the same slot

    def test_does_not_retry_a_4xx(self):
        # An expired or mis-signed slot is the caller's problem; asking again
        # only delays the error.
        script = _Script(put=[httpx.Response(403, text="SignatureDoesNotMatch")])
        with pytest.raises(RuntimeError, match="upload deployment ZIP"):
            _deploy(script)
        assert script.count("PUT") == 1

    def test_shows_the_message_of_serves_answer_to_a_worker_refusal(self):
        # Serve answers a worker's refusal of the program in the envelope and keeps
        # the worker's message, so the error shows that message alone.
        refusal = {"error": "the multipart body has no file part", "error_code": "upload_unreadable"}
        script = _Script(put=[httpx.Response(400, json=refusal)])
        with pytest.raises(RuntimeError) as exc:
            _deploy(script)
        assert "the multipart body has no file part" in str(exc.value)
        assert "Body:" not in str(exc.value)
        assert script.count("PUT") == 1

    def test_retries_serves_answer_to_a_busy_worker(self):
        busy = {"error": "Cmpnd is busy right now.", "error_code": "worker_busy", "retryable": True, "retry_after": 1}
        script = _Script(put=[httpx.Response(503, json=busy, headers={"Retry-After": "1"}), httpx.Response(200)])
        assert str(_deploy(script)) == "dep-123"
        assert script.count("PUT") == 2

    @pytest.mark.parametrize(
        ("deploy", "created"),
        [(_deploy, _CREATE_BODY), (_deploy_authored, _CREATE_BODY)],
        ids=["module", "authored"],
    )
    def test_read_budget_outlasts_serve_waiting_for_a_worker_to_load_the_kernel(self, deploy, created):
        # Serve answers the upload only once a worker has loaded the deployment's
        # kernel, waiting up to 3 minutes when the request has no deadline
        # (deploymentsapi.kernelLoadWaitMax). A client that leaves sooner cuts every
        # attempt short, so a deploy made just after a kernel publish re-sends until
        # the kernel happens to be loaded, and serve records each abandoned attempt
        # as a failed 30-second request.
        script = _Script(post=[httpx.Response(201, json=created)])
        deploy(script)
        upload = script.sent("PUT")[0].extensions["timeout"]
        assert upload["read"] > _SERVE_KERNEL_LOAD_WAIT_SECONDS
        assert upload["connect"] == script.sent("GET")[0].extensions["timeout"]["connect"]


class TestPollResilience:
    """The status GET is idempotent, so a blip on it costs one poll interval,
    never the deployment."""

    def test_rides_through_transport_blips(self):
        script = _Script(
            get=[
                httpx.TimeoutException("read timed out"),
                httpx.ConnectError("connection refused"),
                httpx.RemoteProtocolError("server disconnected"),
                httpx.Response(200, json={"deployment_id": "dep-123", "status": "parsing"}),
                httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"}),
                httpx.Response(200, json=available_signature("dep-123")),
            ]
        )
        result = _deploy(script)
        assert str(result) == "dep-123"
        assert script.count("GET") == 6

    def test_rides_through_a_5xx(self):
        script = _Script(
            get=[
                httpx.Response(503, json={"error": "overloaded"}),
                httpx.Response(500, text="boom"),
                httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready"}),
                httpx.Response(200, json=available_signature("dep-123")),
            ]
        )
        assert str(_deploy(script)) == "dep-123"
        assert script.count("GET") == 4

    def test_gives_up_at_the_callers_timeout(self):
        # Tolerance is bounded by the caller's own budget, and running it out is
        # still a TimeoutError — not some new failure mode.
        script = _Script(get=[httpx.TimeoutException("read timed out")])
        with pytest.raises(TimeoutError):
            _deploy(script, timeout=20)
        assert script.count("GET") >= 2  # it kept trying rather than aborting

    def test_no_poll_may_answer_past_the_callers_deadline(self):
        # A read budget wider than what is left of the timeout would let a poll
        # issued just inside the deadline block well past it — so each read is
        # clipped to the remaining budget, and the last stretch is skipped
        # rather than started.
        script = _Script(get=[httpx.Response(200, json={"deployment_id": "dep-123", "status": "parsing"})])
        with pytest.raises(TimeoutError):
            _deploy(script, timeout=5)
        reads = [r.extensions["timeout"]["read"] for r in script.sent("GET")]
        assert reads == [3, 1]  # 5 - one interval, then 5 - two; never the full 30

    def test_does_not_swallow_a_4xx(self):
        script = _Script(get=[httpx.Response(404, json={"error": "no such deployment"})])
        with pytest.raises(RuntimeError, match="poll deployment status"):
            _deploy(script)
        assert script.count("GET") == 1

    def test_does_not_swallow_a_failed_status(self):
        script = _Script(
            get=[
                httpx.TimeoutException("read timed out"),
                httpx.Response(
                    200,
                    json={"deployment_id": "dep-123", "status": "failed", "failure_phase": "unpack_zip"},
                ),
            ]
        )
        with pytest.raises(deployment.DeployFailed) as exc_info:
            _deploy(script)
        assert exc_info.value.failure_phase == "unpack_zip"


# --- lm_overrides and lm_settings ---


def _ready_with(lm_settings: object) -> list[httpx.Response]:
    return [
        httpx.Response(200, json={"deployment_id": "dep-123", "status": "ready", "lm_settings": lm_settings}),
        httpx.Response(200, json=available_signature("dep-123")),
    ]


def _created_body(script: _Script) -> dict[str, Any]:
    import json

    return json.loads(script.sent("POST")[0].read())


class TestLMOverrides:
    """A deploy sends ``cmpnd.LMOverrides`` as ``lm_overrides``, beside the program's own ``lm``."""

    def test_a_module_deploy_sends_the_overrides_set_and_keeps_the_programs_lm(self):
        script = _Script()
        lm = dspy.LM("openai/gpt-4o-mini", temperature=0.7)
        config = cmpnd.configuration.require_config()
        with _platform(script), dspy.context(lm=lm):
            deployment.deploy_module_under(
                dspy.Predict("question -> answer"),
                None,
                300,
                None,
                None,
                config,
                lm_overrides=cmpnd.LMOverrides(reasoning_effort="high", max_tokens=512),
            )
        body = _created_body(script)
        assert body["lm_overrides"] == {"reasoning_effort": "high", "max_tokens": 512}
        assert body["lm"]["model"] == "openai/gpt-4o-mini"
        assert body["lm"]["sampling"] == {"temperature": 0.7}

    def test_a_bundle_deploy_sends_the_overrides(self):
        script = _Script(post=[httpx.Response(201, json=_CREATE_BODY)])
        with _platform(script):
            deployment.deploy_bundle(
                b"authored-zip",
                deployment.authored.ProgramFacts.minimal(),
                config=cmpnd.configuration.require_config(),
                lm_overrides=cmpnd.LMOverrides(model="openai/gpt-5", temperature=0.0),
            )
        assert _created_body(script)["lm_overrides"] == {"model": "openai/gpt-5", "temperature": 0.0}

    def test_no_overrides_or_empty_ones_send_no_field(self):
        for overrides in (None, cmpnd.LMOverrides()):
            script = _Script(post=[httpx.Response(201, json=_CREATE_BODY)])
            with _platform(script):
                deployment.deploy_bundle(
                    b"authored-zip",
                    deployment.authored.ProgramFacts.minimal(),
                    config=cmpnd.configuration.require_config(),
                    lm_overrides=overrides,
                )
            assert "lm_overrides" not in _created_body(script)

    def test_a_dict_is_refused_before_anything_is_sent(self):
        script = _Script()
        with _platform(script), pytest.raises(TypeError, match=r"cmpnd\.LMOverrides"):
            deployment.deploy_bundle(
                b"authored-zip",
                deployment.authored.ProgramFacts.minimal(),
                config=cmpnd.configuration.require_config(),
                lm_overrides={"temperature": 0.2},  # pyright: ignore[reportArgumentType] -- an untyped caller
            )
        assert script.requests == []

    def test_the_client_passes_the_overrides_through(self):
        overrides = cmpnd.LMOverrides(temperature=0.1)
        program = cmpnd.Program("qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-5-mini"))
        client = cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")
        with mock.patch.object(deployment, "deploy_program", autospec=True) as deploy:
            client.deploy_program(program, lm_overrides=overrides)
        assert deploy.call_args.kwargs["lm_overrides"] is overrides


class TestDeployedLMSettings:
    """The deployed program carries the ready GET's ``lm_settings``, typed."""

    def test_the_ready_answers_settings_decode_onto_the_deployed_program(self):
        settings = {
            "effective": {"default-lm": {"reasoning_effort": {"value": "high", "from": "deploy"}}},
            "record": {"version": 1, "bindings": {}},
        }
        deployed = _deploy(_Script(get=_ready_with(settings)))
        assert deployed.lm_settings is not None
        assert deployed.lm_settings.binding()["reasoning_effort"] == cmpnd.lm_settings.SetTo("high", "deploy")

    def test_a_server_that_answers_none_leaves_it_none(self):
        assert _deploy(_Script()).lm_settings is None

    def test_an_unreadable_answer_does_not_fail_the_deploy(self, caplog):
        with caplog.at_level("WARNING", logger="cmpnd.deployment"):
            deployed = _deploy(_Script(get=_ready_with({"effective": {"default-lm": {"m": {"from": "x"}}}})))
        assert str(deployed) == "dep-123"
        assert deployed.lm_settings is None
        assert any("lm_settings" in r.message for r in caplog.records)


class TestDeployFromCandidate:
    """``deploy_program(from_candidate=)`` names one candidate, and a malformed one sends nothing."""

    def test_the_client_passes_the_candidate_through(self):
        program = cmpnd.Program("qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-5-mini"))
        client = cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")
        with mock.patch.object(deployment, "deploy_program", autospec=True) as deploy:
            client.deploy_program(program, from_candidate="op_KPuid0d4UHWR/ca_5OYLW5LuRlGa")
        assert deploy.call_args.kwargs["from_candidate"] == "op_KPuid0d4UHWR/ca_5OYLW5LuRlGa"

    def test_a_bare_run_is_refused_before_anything_is_sent(self):
        program = cmpnd.Program("qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-5-mini"))
        script = _Script()
        with _platform(script), pytest.raises(ValueError, match="names no candidate"):
            deployment.deploy_program(program, cmpnd.configuration.require_config(), from_candidate="op_KPuid0d4UHWR")
        assert script.requests == []
