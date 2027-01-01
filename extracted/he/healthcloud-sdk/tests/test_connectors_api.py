from __future__ import annotations

import inspect
import unittest

from healthcloud import HCSDK
from healthcloud.connectors.factory import ConnectorFactory
from healthcloud.models.base import to_snake_case


class ConnectorApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sdk = HCSDK(environment="dev", tenant_id="tenant", access_token="token")

    def tearDown(self) -> None:
        self.sdk.close()

    def test_new_connectors_namespace_is_public(self) -> None:
        self.assertTrue(hasattr(self.sdk, "connectors"))
        self.assertFalse(hasattr(self.sdk, "vendors"))
        self.assertEqual(
            self.sdk.connectors._gateway_url,
            "https://dev-api-connectors.health.cloud",
        )

    def test_cal_credentials_are_explicit_and_isolated(self) -> None:
        first = self.sdk.connectors.cal.create_client(api_key="first")
        second = self.sdk.connectors.cal.create_client(api_key="second")
        self.assertEqual(first._creds, {"api_key": "first"})
        self.assertEqual(second._creds, {"api_key": "second"})
        self.assertIsNot(first, second)

    def test_missing_or_blank_credentials_fail_fast(self) -> None:
        with self.assertRaises(TypeError):
            self.sdk.connectors.cal.create_client()  # type: ignore[call-arg]
        with self.assertRaises(ValueError):
            self.sdk.connectors.cal.create_client(api_key="  ")

    def test_mode_defaults_to_sandbox_and_is_validated(self) -> None:
        client = self.sdk.connectors.zus.create_client(
            client_id="id",
            client_secret="secret",
        )
        self.assertEqual(client._creds["mode"], "sandbox")
        with self.assertRaises(ValueError):
            self.sdk.connectors.zus.create_client(
                client_id="id",
                client_secret="secret",
                mode="invalid",  # type: ignore[arg-type]
            )

    def test_access_token_is_propagated_to_live_connector_clients(self) -> None:
        client = self.sdk.connectors.cal.create_client(api_key="key")
        self.sdk.set_access_token("new-token")
        self.assertEqual(client.access_token, "new-token")

    def test_connector_credentials_are_added_to_each_gateway_body(self) -> None:
        client = self.sdk.connectors.cal.create_client(api_key="cal-secret")
        captured = {}

        def fake_post(path, body):
            captured["path"] = path
            captured["body"] = body
            return {}

        client._post_raw = fake_post  # type: ignore[method-assign]
        client.get_event_types()
        self.assertEqual(captured["path"], "/connectors/cal/get-event-types")
        self.assertEqual(captured["body"], {"api_key": "cal-secret"})

    def test_gateway_auth_always_uses_healthcloud_bearer_token(self) -> None:
        client = self.sdk.connectors.stedi.create_client(api_key="stedi-secret")
        headers = client._headers()
        self.assertEqual(headers["Authorization"], "Bearer token")

    def test_error_redaction_never_exposes_connector_secrets(self) -> None:
        client = self.sdk.connectors.cal.create_client(api_key="cal-secret")
        redacted = client._redact_value(
            {
                "api_key": "cal-secret",
                "message": "request failed for cal-secret",
            }
        )
        self.assertEqual(redacted["api_key"], "[REDACTED]")
        self.assertNotIn("cal-secret", redacted["message"])

    def test_connector_payload_keys_are_normalized_recursively(self) -> None:
        payload = to_snake_case(
            {
                "patientId": "patient-1",
                "FHIRID": "fhir-1",
                "nestedValue": [{"createdAt": "2026-07-16"}],
            }
        )
        self.assertEqual(
            payload,
            {
                "patient_id": "patient-1",
                "fhir_id": "fhir-1",
                "nested_value": [{"created_at": "2026-07-16"}],
            },
        )
        client = self.sdk.connectors.cal.create_client(api_key="cal-secret")
        merged = client._merge(
            client._creds,
            {
                "patientId": "patient-1",
                "nestedValue": [{"createdAt": "2026-07-16"}],
            },
        )
        self.assertEqual(
            merged,
            {
                "api_key": "cal-secret",
                "patient_id": "patient-1",
                "nested_value": [{"created_at": "2026-07-16"}],
            },
        )

    def test_response_models_coerce_nested_snake_case_data(self) -> None:
        from healthcloud.connectors.anthropic.models import AnthropicMessageResponse

        response = AnthropicMessageResponse.from_dict(
            {
                "id": "message-1",
                "content": [{"type": "text", "text": "hello"}],
                "stopReason": "end_turn",
            }
        )
        self.assertIsNotNone(response)
        assert response is not None and response.data is not None
        self.assertEqual(response.data.stop_reason, "end_turn")
        self.assertEqual(response.data.content[0].text, "hello")

    def test_operation_kwargs_cannot_replace_scoped_secrets(self) -> None:
        client = self.sdk.connectors.stedi.create_client(api_key="scoped-secret")
        merged = client._merge(client._creds, {"api_key": "override", "claim_id": "1"})
        self.assertEqual(merged["api_key"], "scoped-secret")
        self.assertEqual(merged["claim_id"], "1")

    def test_merge_request_typed_fields_win_over_extra_collision(self) -> None:
        from healthcloud.connectors.stedi.generated_requests import StediSubmitClaimRequest

        client = self.sdk.connectors.stedi.create_client(api_key="scoped-secret")
        request = StediSubmitClaimRequest(
            claim_type="professional",
            extra={"claim_type": "SHOULD_LOSE", "vendor_only": "kept"},
        )
        merged = client._merge_request(client._creds, request)
        # Declared typed field must beat the opaque ``extra`` collision.
        self.assertEqual(merged["claim_type"], "professional")
        # Non-colliding opaque passthrough keys are still flattened in.
        self.assertEqual(merged["vendor_only"], "kept")
        # ``extra`` is flattened, never nested.
        self.assertNotIn("extra", merged)
        # Credentials are still applied last.
        self.assertEqual(merged["api_key"], "scoped-secret")

    def test_operation_context_can_override_connector_defaults(self) -> None:
        from healthcloud.connectors.athena_health.generated_requests import AthenaListPatientsByDepartmentRequest

        client = self.sdk.connectors.athena_health.create_client(
            secret_key="secret",
            practice_id="practice",
            department_id="default-department",
            provider_id="default-provider",
        )
        captured = {}

        def fake_post(path, body):
            captured["body"] = body
            return {}

        client._post_raw = fake_post  # type: ignore[method-assign]
        client.list_patients_by_department(AthenaListPatientsByDepartmentRequest(department_id="override-department"))
        self.assertEqual(captured["body"]["secret_key"], "secret")
        self.assertEqual(captured["body"]["practice_id"], "practice")
        self.assertEqual(captured["body"]["department_id"], "override-department")
        self.assertEqual(captured["body"]["provider_id"], "default-provider")
        self.assertEqual(captured["body"]["mode"], "sandbox")

    def test_credential_free_connector_uses_the_same_factory_flow(self) -> None:
        client = self.sdk.connectors.nppes.create_client()
        self.assertEqual(client._creds, {})

    def test_every_connector_factory_can_create_a_client(self) -> None:
        for name, factory in vars(self.sdk.connectors).items():
            if not isinstance(factory, ConnectorFactory):
                continue
            signature = inspect.signature(factory.create_client)
            kwargs = {}
            for param in signature.parameters.values():
                if param.name == "mode":
                    continue
                if param.default is inspect.Parameter.empty:
                    kwargs[param.name] = (
                        "https://example.com"
                        if param.name in {"base_url", "redirect_uri", "initiator_url"}
                        else f"test-{param.name}"
                    )
            # SteadyMD accepts either ``api_key`` or its legacy ``token``
            # alias; both are optional in the signature but one is required
            # at runtime.  Supply the canonical key for this factory smoke.
            if name == "steadymd" and not (kwargs.get("api_key") or kwargs.get("token")):
                kwargs["api_key"] = "test-api_key"
            with self.subTest(connector=name):
                client = factory.create_client(**kwargs)
                self.assertEqual(client.base_url, self.sdk.connectors._gateway_url)
                self.assertEqual(client.access_token, "token")


if __name__ == "__main__":
    unittest.main()
