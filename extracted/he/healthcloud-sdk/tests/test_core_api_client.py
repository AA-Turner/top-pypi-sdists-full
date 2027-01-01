import json
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPResponse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from traceback import format_exception
from urllib.parse import urlparse
from uuid import UUID

import pytest

from healthcloud import HCSDK, HealthCloudApiClient, HealthCloudApiError
from healthcloud.core import models

SECRET = "synthetic.private.secret"
DEVICE_ID = "01234567-89ab-4def-8123-0123456789ab"
DEVICE = {"device_id": DEVICE_ID, "platform": "Web", "created_at": "2026-01-01", "last_seen_at": "2026-01-01"}


@contextmanager
def service(response):
    visits = []

    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            payload = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            visits.append((self.command, self.path, self.headers.get("Authorization"), payload))
            status, headers, body = response(self.command, self.path)
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = respond

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", visits
        finally:
            server.shutdown()
            thread.join()


def reply(status, payload):
    return status, {"Content-Type": "application/json"}, json.dumps(payload).encode()


def assert_safe(error, code, status=None):
    assert error.code == code
    assert error.status_code == status
    assert error.__cause__ is None
    assert error.__context__ is None
    assert SECRET not in str(error) + repr(vars(error)) + "".join(format_exception(error))


def registration():
    return models.DeviceRegistrationRequest(device=models.DeviceRegistration(platform="Web"))


@pytest.mark.parametrize("status", [401, 403, 404])
def test_core_status_only_skips_the_error_body(status, monkeypatch):
    reads = []
    original_read = HTTPResponse.read

    def read(response, *args, **kwargs):
        reads.append(response.status)
        return original_read(response, *args, **kwargs)

    monkeypatch.setattr(HTTPResponse, "read", read)
    with service(lambda *_: (status, {"Content-Type": "application/problem+json"}, SECRET.encode())) as (
        origin,
        visits,
    ):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        with pytest.raises(HealthCloudApiError) as error:
            client.get_patient_identity()
        assert_safe(error.value, "http_error", status)
        assert len(visits) == 1
    assert reads == []


def test_uses_only_the_current_core_bearer_and_origin():
    tokens = iter(["first.token", "second.token", " "])
    with service(lambda *_: reply(200, {"tenant": "test", "patient_id": "patient"})) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin + "/", access_token_provider=lambda: next(tokens))
        assert client.get_patient_identity().patient_id == "patient"
        assert client.get_patient_identity().tenant == "test"
        with pytest.raises(HealthCloudApiError) as error:
            client.get_patient_identity()
        assert_safe(error.value, "token_unavailable")
        assert [(method, path, auth) for method, path, auth, _ in visits] == [
            ("GET", "/v1/me/patient-identity", "Bearer first.token"),
            ("GET", "/v1/me/patient-identity", "Bearer second.token"),
        ]
        with pytest.raises(HealthCloudApiError) as error:
            HealthCloudApiClient(base_url="http://core.example.test", access_token_provider=lambda: SECRET)
        assert_safe(error.value, "invalid_origin")


def test_uses_the_typed_patient_contract():
    responses = iter(
        [
            reply(200, {"tenant": "test", "patient_id": "patient"}),
            reply(200, {"devices": [DEVICE], "total": 1, "patient_id": "patient"}),
            reply(201, {"device": DEVICE}),
            reply(200, {"deleted": DEVICE_ID}),
            reply(200, {"push_permitted": None}),
            reply(200, {"push_permitted": False}),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.get_patient_identity().tenant == "test"
        assert client.list_push_devices().devices[0].device_id == DEVICE_ID
        assert client.register_push_device(registration()).device.device_id == DEVICE_ID
        assert client.remove_push_device(UUID(DEVICE_ID)).deleted == DEVICE_ID
        assert client.get_push_consent().push_permitted is None
        assert client.set_push_consent(models.PushConsentRequest(push_permitted=False)).push_permitted is False
        assert [(method, path, json.loads(body) if body else None) for method, path, _, body in visits] == [
            ("GET", "/v1/me/patient-identity", None),
            ("GET", "/v1/me/push-devices", None),
            ("POST", "/v1/me/push-devices", {"device": {"platform": "Web"}}),
            ("DELETE", f"/v1/me/push-devices/{DEVICE_ID}", None),
            ("GET", "/v1/me/push-consent", None),
            ("PUT", "/v1/me/push-consent", {"push_permitted": False}),
        ]


def test_reads_the_assigned_case_contract():
    report = {
        "encounter_id": "assigned-encounter",
        "report_id": "completed-intake",
        "symptoms": ["Synthetic symptom"],
        "confirmation": {
            "version": "1",
            "confirmed_version": "1",
            "answers_sha256": "a" * 64,
            "completed_at": "2026-01-01T00:00:00Z",
            "status": "completed",
        },
    }
    replies = {
        "/v1/me/practitioner-identity": {"tenant": "synthetic", "practitioner_id": "linked-practitioner"},
        "/v1/provider/encounters?limit=20": {"encounters": [], "next_offset": 20},
        "/v1/provider/encounters/assigned-encounter/intake?offset=3": {"reports": [report], "next_offset": None},
        "/v1/provider/encounters/assigned-encounter/intake/completed-intake": report,
    }
    with service(lambda _, path: reply(200, replies[path])) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.get_practitioner_identity().practitioner_id == "linked-practitioner"
        empty = client.list_assigned_encounters(limit=20)
        assert empty.encounters == []
        assert empty.next_offset == 20
        assert client.list_encounter_intake("assigned-encounter", offset=3).reports[0].report_id == "completed-intake"
        assert client.get_encounter_intake("assigned-encounter", "completed-intake").symptoms == ["Synthetic symptom"]
        assert [(method, path, auth, body) for method, path, auth, body in visits] == [
            ("GET", path, "Bearer " + SECRET, b"") for path in replies
        ]


def test_enrolls_authenticated_practitioner_without_client_selected_identity():
    with service(lambda *_: reply(200, {"tenant": "synthetic", "practitioner_id": "linked-practitioner"})) as (
        origin,
        visits,
    ):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        identity = client.enroll_practitioner()
        assert (identity.tenant, identity.practitioner_id) == ("synthetic", "linked-practitioner")
        assert visits == [("POST", "/v1/me/practitioner-enrollment", "Bearer " + SECRET, b"")]


def test_reads_authenticated_provider_self_profile():
    profile = {
        "tenant": "synthetic",
        "practitioner_id": "linked-practitioner",
        "active": False,
        "onboarding": {"completed_steps": ["profile"], "review_status": "pending_review"},
    }
    with service(lambda *_: reply(200, profile)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        result = client.get_provider_self_profile()
        assert (result.tenant, result.practitioner_id, result.active) == ("synthetic", "linked-practitioner", False)
        assert result.onboarding.completed_steps == ["profile"]
        assert visits == [("GET", "/v1/provider/me", "Bearer " + SECRET, b"")]


def test_updates_authenticated_provider_self_profile_with_observed_version():
    profile = {
        "tenant": "synthetic",
        "practitioner_id": "linked-practitioner",
        "version_id": "updated",
        "last_name": "Taylor",
        "active": False,
        "onboarding": {"completed_steps": []},
    }
    with service(lambda *_: reply(200, profile)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        update = models.ProviderSelfProfilePatch(version_id="observed", last_name="Taylor")
        result = client.update_provider_self_profile(update)
        assert (result.last_name, result.version_id) == ("Taylor", "updated")
        [(method, path, authorization, payload)] = visits
        assert (method, path, authorization) == ("PATCH", "/v1/provider/me", "Bearer " + SECRET)
        assert json.loads(payload) == {"version_id": "observed", "last_name": "Taylor"}


def test_client_diagnostics_are_safe(caplog, monkeypatch):
    responses = iter(
        [
            reply(401, {"message": SECRET}),
            reply(403, {"message": SECRET}),
            reply(200, {"push_permitted": SECRET}),
            (200, {}, SECRET.encode()),
        ]
    )

    def broken_supplier():
        raise RuntimeError(SECRET)

    def broken_request(*_args, **_kwargs):
        raise OSError(SECRET)

    with service(lambda *_: next(responses)) as (origin, visits):
        broken = HealthCloudApiClient(base_url=origin, access_token_provider=broken_supplier)
        with pytest.raises(HealthCloudApiError) as error:
            broken.get_push_consent()
        assert_safe(error.value, "token_unavailable")
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        for code, status in (
            ("http_error", 401),
            ("http_error", 403),
            ("invalid_response", 200),
            ("invalid_response", 200),
        ):
            with pytest.raises(HealthCloudApiError) as error:
                client.get_push_consent()
            assert_safe(error.value, code, status)
        with pytest.raises(HealthCloudApiError) as error:
            client.remove_push_device(SECRET + "/../other")
        assert_safe(error.value, "invalid_request")
        monkeypatch.setattr("healthcloud.core.client.HTTPConnection.request", broken_request)
        with pytest.raises(HealthCloudApiError) as error:
            client.get_push_consent()
        assert_safe(error.value, "transport_error")
        assert len(visits) == 4
    assert SECRET not in caplog.text


def test_serializes_mounted_photon_routes():
    encounter = "synthetic/encounter"
    route = "/v1/provider/encounters/synthetic%2Fencounter/prescription-drafts"
    draft_route = f"{route}/{DEVICE_ID}"
    timestamp = "2026-01-01T00:00:00Z"
    medication = {
        "treatment_id": "synthetic",
        "instructions": "Fixture text",
        "dispense_quantity": 1,
        "dispense_unit": "fixture",
        "days_supply": 1,
        "fills_allowed": 0,
        "dispense_as_written": False,
    }
    draft = {"draft_id": DEVICE_ID, "medication": medication, "version": 1}
    edited = {**medication, "pharmacist_notes": None}
    approval = {
        "approval_id": DEVICE_ID,
        "draft_id": DEVICE_ID,
        "draft_version": 1,
        "photon_patient_id": "test-patient",
        "photon_prescriber_id": "test-prescriber",
        "photon_prescription_id": None,
        "verified_at": None,
    }
    verified = {**approval, "photon_prescription_id": "test-prescription", "verified_at": timestamp}
    pharmacy = {"id": "test-pharmacy", "name": "Synthetic Pharmacy", "phone": None}
    order = {
        "approval_id": DEVICE_ID,
        "order_id": DEVICE_ID,
        "photon_pharmacy_id": pharmacy["id"],
        "photon_order_id": "test-order",
        "status": "order_created",
    }
    patient = {
        "order_id": DEVICE_ID,
        "status": "sent",
        "sent_at": timestamp,
        "fulfillment_status": "ready",
        "fulfillment_updated_at": timestamp,
    }
    responses = iter(
        [
            reply(200, patient),
            reply(200, {"drafts": [draft], "next_offset": 3}),
            reply(200, draft),
            reply(200, approval),
            reply(200, order),
            reply(200, order),
            reply(200, [pharmacy]),
            reply(201, draft),
            reply(200, draft),
            reply(200, {**draft, "version": 2, "medication": edited}),
            reply(
                200,
                {
                    **approval,
                    "medication": medication,
                    "photon_organization_id": "org_test_sandbox",
                    "signing_dispatch_expires_at": timestamp,
                },
            ),
            reply(200, verified),
            reply(200, order),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        patient_status = client.get_patient_prescription_order_status(DEVICE_ID)
        assert patient_status.sent_at.year == 2026
        assert patient_status.fulfillment_status == "ready"
        assert patient_status.fulfillment_updated_at.year == 2026
        assert client.list_prescription_drafts(encounter, limit=3, offset=0).next_offset == 3
        assert client.get_prescription_draft(encounter, DEVICE_ID).medication.treatment_id == "synthetic"
        assert client.get_current_prescription_approval(encounter, DEVICE_ID).approval_id == UUID(DEVICE_ID)
        assert client.get_prescription_order(encounter, DEVICE_ID).status == "order_created"
        assert client.verify_photon_order_readback(encounter, DEVICE_ID).photon_order_id == "test-order"
        assert client.search_photon_pickup_pharmacies(encounter, DEVICE_ID, "Test + Rx")[0].id == pharmacy["id"]
        new = models.CreateDraft.model_validate({"draft_id": DEVICE_ID, "medication": medication})
        assert client.create_prescription_draft(encounter, new).version == 1
        assert client.create_prescription_draft(encounter, new).version == 1
        edit = models.EditDraft.model_validate({"version": 1, "medication": edited})
        assert client.edit_prescription_draft(encounter, DEVICE_ID, edit).version == 2
        reservation = models.ReserveApproval(
            draft_version=1, photon_organization_id="org_test_sandbox", photon_prescriber_id="test-provider"
        )
        review = client.start_prescription_approval(encounter, DEVICE_ID, reservation=reservation)
        assert review.draft_id == UUID(DEVICE_ID)
        assert review.photon_organization_id == "org_test_sandbox"
        assert review.signing_dispatch_expires_at.year == 2026
        verify = models.VerifyApproval(photon_prescription_id="test-prescription")
        assert client.verify_prescription_approval(encounter, DEVICE_ID, DEVICE_ID, verify).verified_at.year == 2026
        send = models.SubmitOrder(photon_pharmacy_id=pharmacy["id"])
        assert client.submit_prescription_order(encounter, DEVICE_ID, send).order_id == UUID(DEVICE_ID)
    assert [(method, path, json.loads(body) if body else None) for method, path, _, body in visits] == [
        ("GET", f"/v1/me/prescription-orders/{DEVICE_ID}", None),
        ("GET", f"{route}?limit=3&offset=0", None),
        ("GET", draft_route, None),
        ("GET", f"{draft_route}/photon-approvals/current", None),
        ("GET", f"{draft_route}/photon-orders/current", None),
        ("GET", f"{draft_route}/photon-orders/current/verification", None),
        ("GET", f"{draft_route}/photon-pharmacies?name=Test+%2B+Rx", None),
        ("POST", route, {"draft_id": DEVICE_ID, "medication": medication}),
        ("POST", route, {"draft_id": DEVICE_ID, "medication": medication}),
        ("PATCH", draft_route, {"version": 1, "medication": edited}),
        ("POST", f"{draft_route}/photon-approvals", reservation.model_dump()),
        (
            "PUT",
            f"{draft_route}/photon-approvals/{DEVICE_ID}/verification",
            {"photon_prescription_id": "test-prescription"},
        ),
        ("POST", f"{draft_route}/photon-orders", {"photon_pharmacy_id": pharmacy["id"]}),
    ]
    assert all(authorization == f"Bearer {SECRET}" for _, _, authorization, _ in visits)


def test_photon_array_validation_and_denial_are_safe():
    responses = iter([reply(200, {"message": SECRET}), reply(200, [{"id": SECRET}]), reply(403, {"message": SECRET})])
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        for _ in range(2):
            with pytest.raises(HealthCloudApiError) as error:
                client.search_photon_pickup_pharmacies("fixture", DEVICE_ID, SECRET)
            assert_safe(error.value, "invalid_response", 200)
        with pytest.raises(HealthCloudApiError) as error:
            client.submit_prescription_order("fixture", DEVICE_ID, models.SubmitOrder(photon_pharmacy_id="synthetic"))
        assert_safe(error.value, "http_error", 403)
        assert len(visits) == 3


def test_uses_mounted_communications_routes_and_idempotency():
    timestamp = "2026-01-01T00:00:00Z"
    message = {
        "message_id": "test-message",
        "encounter_id": "test/encounter",
        "sender": "patient",
        "text": "Synthetic",
        "sent_at": timestamp,
    }
    thread = {"encounter_id": "test/encounter", "messages": [message], "total": 1, "can_send": True}
    sent = {"message": message, "created": True, "recipient_notified": False}
    notification = {
        "id": "test/notification",
        "title": "Synthetic",
        "description": "Synthetic",
        "icon": None,
        "severity": "info",
        "createdAt": timestamp,
        "read": False,
    }
    inbox = {"patient_id": "test", "notifications": [notification], "total": 1, "unread_count": 1, "truncated": False}
    video = {
        "app_id": "test-app",
        "appointment_id": "test/appointment",
        "channel_id": "test-channel",
        "expires_at": timestamp,
        "role": "patient",
        "rtc_token": "synthetic-video",
        "ttl_seconds": 60,
        "uid": 42,
    }
    scheduled = {
        "appointment_id": "scheduled-appointment",
        "start": timestamp,
        "end": "2026-01-01T01:00:00.000Z",
        "status": "scheduled",
    }
    responses = iter(
        [
            reply(200, thread),
            reply(200, inbox),
            reply(200, thread),
            reply(201, sent),
            reply(200, {**sent, "created": False}),
            reply(201, notification),
            reply(200, {**notification, "read": True}),
            reply(200, video),
            reply(201, {**sent, "recipient_notified": True}),
            reply(200, {**video, "role": "provider"}),
            reply(200, {"appointments": [scheduled]}),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        outgoing = models.SendEncounterMessageRequest(idempotency_key=DEVICE_ID, text="Synthetic")
        assert client.list_encounter_messages("test/encounter").messages[0].text == "Synthetic"
        assert client.list_notifications(limit=2, unread_only=False).unread_count == 1
        assert client.list_provider_encounter_messages("test/encounter").can_send
        assert client.send_encounter_message("test/encounter", outgoing).created
        assert not client.send_encounter_message("test/encounter", outgoing).created
        assert client.add_notification(models.CreateNotificationRequest(title="Synthetic")).id == "test/notification"
        assert client.mark_notification_read("test/notification", models.MarkNotificationReadRequest(read=True)).read
        assert client.create_appointment_telehealth_token("test/appointment").uid == 42
        generated_key_request = models.SendEncounterMessageRequest(idempotency_key="", text="Synthetic")
        assert client.send_provider_encounter_message("test/encounter", generated_key_request).recipient_notified
        assert client.create_provider_appointment_telehealth_token("test/appointment").role == "provider"
        result = client.list_provider_video_appointments()
        assert result.appointments[0].appointment_id == scheduled["appointment_id"]
        assert result.appointments[0].status == "scheduled"
        assert result.appointments[0].start.utcoffset().total_seconds() == 0
    sent_body = {"text": "Synthetic", "idempotency_key": DEVICE_ID}
    assert [(method, route, json.loads(body) if body else None) for method, route, _, body in visits] == [
        ("GET", "/v1/me/encounters/test%2Fencounter/messages", None),
        ("GET", "/v1/me/notifications?limit=2&unread_only=false", None),
        ("GET", "/v1/provider/encounters/test%2Fencounter/messages", None),
        ("POST", "/v1/me/encounters/test%2Fencounter/messages", sent_body),
        ("POST", "/v1/me/encounters/test%2Fencounter/messages", sent_body),
        ("POST", "/v1/me/notifications", {"title": "Synthetic", "read": False, "severity": "info"}),
        ("PUT", "/v1/me/notifications/test%2Fnotification", {"read": True}),
        ("POST", "/v1/me/appointments/test%2Fappointment/telehealth/token", None),
        ("POST", "/v1/provider/encounters/test%2Fencounter/messages", {**sent_body, "idempotency_key": ""}),
        ("POST", "/v1/provider/appointments/test%2Fappointment/telehealth/token", None),
        ("GET", "/v1/provider/appointments/telehealth", None),
    ]
    assert all(authorization == f"Bearer {SECRET}" for _, _, authorization, _ in visits)


def test_provider_video_schedule_distinguishes_empty_from_denied_or_unavailable():
    responses = iter(
        [
            reply(200, {"appointments": []}),
            reply(403, {"error": SECRET}),
            reply(503, {"error": SECRET}),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.list_provider_video_appointments().appointments == []
        for status in (403, 503):
            with pytest.raises(HealthCloudApiError) as error:
                client.list_provider_video_appointments()
            assert_safe(error.value, "http_error", status)
    assert visits == [("GET", "/v1/provider/appointments/telehealth", f"Bearer {SECRET}", b"")] * 3


def test_communications_path_rejection_and_denial_are_safe():
    supplied = iter([SECRET])
    with service(lambda *_: reply(403, {"message": SECRET})) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: next(supplied))
        with pytest.raises(HealthCloudApiError) as error:
            client.list_encounter_messages("..")
        assert_safe(error.value, "invalid_request")
        with pytest.raises(HealthCloudApiError) as error:
            client.send_provider_encounter_message("test/encounter", models.SendEncounterMessageRequest(text=SECRET))
        assert_safe(error.value, "http_error", 403)
        assert len(visits) == 1


def test_legacy_destination_and_auth_are_independent():
    with (
        service(lambda *_: reply(200, {"tenant": "test", "patient_id": "patient"})) as (origin, visits),
        service(lambda *_: reply(200, {"devices": [], "total": 0, "patient_id": "patient"})) as (
            legacy_url,
            legacy_visits,
        ),
        HCSDK(base_url_overrides={"patient": legacy_url}) as legacy,
    ):
        legacy.set_access_token("legacy.token")
        HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET).get_patient_identity()
        legacy.patient.list_push_devices()
        assert visits[0][1:3] == ("/v1/me/patient-identity", f"Bearer {SECRET}")
        assert legacy_visits[0][1:3] == ("/patients/push-devices", "Bearer legacy.token")


@pytest.mark.parametrize("status", [302, 307, 308])
def test_client_follows_no_redirect(status, caplog):
    location = "/target?canary=" + SECRET
    with (
        service(lambda *_: (status, {"Location": location}, SECRET.encode())) as (origin, visits),
        service(lambda *_: reply(200, {})) as (other, other_visits),
    ):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        for target in (location, other + location):
            location = target
            with pytest.raises(HealthCloudApiError) as error:
                client.register_push_device(registration())
            assert_safe(error.value, "http_error", status)
        assert [urlparse(path).path for _, path, _, _ in visits] == ["/v1/me/push-devices"] * 2
        assert not other_visits
        assert SECRET not in caplog.text


def test_reads_e_prescribing_catalog_and_readiness():
    concept = {
        "code": "med_1",
        "preferred_term": "amoxicillin 500 MG Oral Capsule",
        "tty": "SCD",
        "treatment_id": "med_1",
        "strength": "500 MG",
        "form": "capsule",
    }
    browser = {"client_id": "synthetic-spa-client", "organization_id": "org_synthetic"}
    responses = iter(
        [
            reply(200, {"concepts": [concept]}),
            reply(200, {"available": True, "browser_configuration": browser}),
            reply(200, {"available": False, "photon_patient_status": "pending"}),
            reply(200, {"browser_configuration": browser}),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.lookup_provider_medications("amox + clav").concepts[0].treatment_id == "med_1"
        availability = client.get_provider_photon_availability("test/encounter", include_browser_configuration=True)
        assert availability.browser_configuration.organization_id == "org_synthetic"
        provisioning = client.get_provider_photon_availability(
            "test/encounter", include_browser_configuration=True, include_patient_status=True
        )
        assert provisioning.photon_patient_status == "pending"
        assert client.get_photon_prescriber_availability("test/encounter").browser_configuration.client_id == (
            "synthetic-spa-client"
        )
    assert [(method, path, auth) for method, path, auth, _ in visits] == [
        ("GET", "/v1/provider/medications/lookup?q=amox+%2B+clav", f"Bearer {SECRET}"),
        (
            "GET",
            "/v1/provider/encounters/test%2Fencounter/photon-availability?include_browser_configuration=true",
            f"Bearer {SECRET}",
        ),
        (
            "GET",
            "/v1/provider/encounters/test%2Fencounter/photon-availability?include_browser_configuration=true&include_patient_status=true",
            f"Bearer {SECRET}",
        ),
        ("GET", "/v1/provider/encounters/test%2Fencounter/photon-prescriber", f"Bearer {SECRET}"),
    ]


def test_prescribing_setup_prepares_the_patient_and_links_the_prescriber(monkeypatch):
    sent = []
    send = HTTPConnection.request

    def record(connection, method, url, body=None, headers=None, **kwargs):
        sent.append(headers.get("X-Photon-Access-Token"))
        return send(connection, method, url, body=body, headers=headers, **kwargs)

    monkeypatch.setattr(HTTPConnection, "request", record)
    with service(lambda *_: reply(204, {})) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.prepare_photon_patient("test/encounter") is None
        assert client.connect_photon_prescriber("test/encounter", "synthetic.photon-token") is None
        with pytest.raises(HealthCloudApiError) as refused:
            client.connect_photon_prescriber("encounter", "bad\r\ntoken")
        assert refused.value.code == "invalid_request"
    assert [(method, path) for method, path, _, _ in visits] == [
        ("POST", "/v1/provider/encounters/test%2Fencounter/photon-patient"),
        ("POST", "/v1/provider/encounters/test%2Fencounter/photon-prescriber"),
    ]
    assert sent == [None, "synthetic.photon-token"]


def test_prescriber_profile_and_platform_invitation_use_separate_core_routes():
    responses = iter(
        [
            reply(200, {"status": "connection_required"}),
            reply(200, {"status": "connected", "photon_prescriber_id": "prescriber-fixture"}),
            reply(200, {"status": "expired", "resend_version": "3"}),
            reply(204, {}),
        ]
    )
    with service(lambda *_: next(responses)) as (origin, visits):
        client = HealthCloudApiClient(base_url=origin, access_token_provider=lambda: SECRET)
        assert client.get_self_photon_prescriber().status == "connection_required"
        assert client.get_self_photon_prescriber().photon_prescriber_id == "prescriber-fixture"
        assert client.platform_get_photon_prescriber("acme", "provider/one").resend_version == "3"
        assert client.platform_resend_photon_prescriber_invite("acme", "provider/one", "3") is None
    assert [(method, path) for method, path, _, _ in visits] == [
        ("GET", "/v1/provider/me/photon-prescriber"),
        ("GET", "/v1/provider/me/photon-prescriber"),
        ("GET", "/provider/platform/providers/acme/provider%2Fone/photon-prescriber"),
        ("POST", "/provider/platform/providers/acme/provider%2Fone/photon-prescriber/resend?version_id=3"),
    ]
    assert visits[-1][3] == b""
