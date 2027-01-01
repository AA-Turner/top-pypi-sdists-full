import hashlib
import hmac
import json
import pathlib
import typing
import unittest

from kite_sa import webhooks
from kite_sa.webhooks import SIGNATURE_HEADER, WebhookError, parse_event, verify_signature

SPEC = pathlib.Path(__file__).resolve().parents[3] / "src" / "lib" / "api-v1" / "openapi.v1.json"

# Known vector: HMAC-SHA256 over f"{t}.{body}", the scheme in
# src/lib/api-v1/webhook-signature.ts (the JS SDK test uses the same one and
# checks it against the server's signer).
SECRET = "whsec_test_secret"
T = 1758880800
BODY = '{"id":"evt_1","type":"listing.created"}'
V1 = "b1c2bd8269f7de0912319e710fa311f2e5c76cabc8a23ec0f8e901c6fe5233f9"
HEADER = f"t={T},v1={V1}"


class VerifySignatureTest(unittest.TestCase):
    def test_header_name(self):
        self.assertEqual(SIGNATURE_HEADER, "Kite-Signature")

    def test_accepts_the_known_vector(self):
        self.assertTrue(verify_signature(HEADER, BODY, SECRET, now=T + 10))
        self.assertTrue(verify_signature(HEADER, BODY.encode(), SECRET, now=T))

    def test_rejects_changed_body_or_wrong_secret(self):
        r = verify_signature(HEADER, BODY + " ", SECRET, now=T)
        self.assertEqual((r.valid, r.reason), (False, "no_match"))
        self.assertEqual(verify_signature(HEADER, BODY, "whsec_other", now=T).reason, "no_match")

    def test_rotation_list(self):
        self.assertTrue(verify_signature(HEADER, BODY, ["whsec_new", SECRET], now=T))

    def test_either_secret_during_a_rotation_overlap(self):
        # The server sends one v1 per live secret, new first.
        import hashlib, hmac
        new = hmac.new(b"whsec_new", f"{T}.{BODY}".encode(), hashlib.sha256).hexdigest()
        both = f"t={T},v1={new},v1={V1}"
        self.assertTrue(verify_signature(both, BODY, SECRET, now=T))
        self.assertTrue(verify_signature(both, BODY, "whsec_new", now=T))
        self.assertEqual(verify_signature(both, BODY, "whsec_other", now=T).reason, "no_match")

    def test_five_minute_window(self):
        self.assertEqual(verify_signature(HEADER, BODY, SECRET, now=T + 301).reason, "too_old")
        self.assertEqual(verify_signature(HEADER, BODY, SECRET, now=T - 301).reason, "too_old")
        self.assertTrue(verify_signature(HEADER, BODY, SECRET, now=T + 300))
        self.assertTrue(verify_signature(HEADER, BODY, SECRET, now=T + 900, tolerance_seconds=1000))

    def test_malformed(self):
        for h in (None, "", "garbage", f"t={T}", f"v1={V1}", f"t=x,v1={V1}", f"t=nan,v1={V1}", f"t=,v1={V1}"):
            self.assertEqual(verify_signature(h, BODY, SECRET, now=T).reason, "malformed", h)


def sign(body, secret=SECRET, t=T):
    return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()


DATA = {
    "listing_id": 128647, "city": "Riyadh", "neighborhood_en": "Al Malqa", "neighborhood_ar": "الملقا",
    "listing_type": "rent", "listing_category": "residential", "property_type": "apartment",
    "price_yearly_sar": 60000, "price_as_posted_sar": 5000, "rent_frequency": "monthly",
    "bedrooms": 3, "bathrooms": 2, "area_sqm": 145, "lat": 24.8, "lng": 46.6,
    "url": "https://kite.sa/en/listing/128647",
}


class ParseEventTest(unittest.TestCase):
    def test_parses_a_verified_event(self):
        body = json.dumps({"id": "evt_1", "type": "listing.created", "created": "2026-09-21T10:00:00.000Z", "data": DATA})
        event = parse_event(sign(body), body, SECRET, now=T)
        self.assertEqual(event["type"], "listing.created")
        self.assertEqual(event["data"]["listing_id"], 128647)
        self.assertNotIn("test", event)
        self.assertEqual(parse_event(sign(body), body.encode(), SECRET, now=T), event)

    def test_test_events(self):
        body = json.dumps({"id": "evt_test_1", "type": "listing.updated", "created": "x", "test": True,
                           "data": {**DATA, "changed_fields": ["bedrooms"], "previous_attributes": {"bedrooms": 2}}})
        event = parse_event(sign(body), body, SECRET, now=T)
        self.assertIs(event.get("test"), True)

    def test_rejects_a_bad_signature(self):
        body = json.dumps({"id": "evt_1", "type": "listing.created", "created": "x", "data": DATA})
        with self.assertRaises(WebhookError) as cm:
            parse_event(sign(body, "whsec_other"), body, SECRET, now=T)
        self.assertEqual(cm.exception.reason, "no_match")
        with self.assertRaises(WebhookError) as cm:
            parse_event(sign(body), body, SECRET, now=T + 301)
        self.assertEqual(cm.exception.reason, "too_old")

    def test_rejects_unknown_types_and_non_events(self):
        for body, reason in (
            (json.dumps({"id": "evt_1", "type": "listing.other", "created": "x", "data": DATA}), "unknown_type"),
            ("not json", "invalid_json"),
            ("[]", "invalid_json"),
        ):
            with self.assertRaises(WebhookError) as cm:
                parse_event(sign(body), body, SECRET, now=T)
            self.assertEqual(cm.exception.reason, reason, body)


class EventTypesMatchSpecTest(unittest.TestCase):
    """The hand-written TypedDicts against the spec's `webhooks` schemas."""

    spec = json.loads(SPEC.read_text())

    def schema(self, ref):
        return self.spec["components"]["schemas"][ref.rsplit("/", 1)[-1]]

    def test_every_event_type(self):
        self.assertEqual(set(self.spec["webhooks"]), set(webhooks.WEBHOOK_EVENT_TYPES))
        self.assertEqual(set(typing.get_args(webhooks.WebhookEventType)), set(webhooks.WEBHOOK_EVENT_TYPES))

    def test_fields_and_required_keys(self):
        classes = {typing.get_type_hints(c)["type"].__args__[0]: c for c in typing.get_args(webhooks.WebhookEvent)}
        self.assertEqual(set(classes), set(webhooks.WEBHOOK_EVENT_TYPES))
        for name, entry in self.spec["webhooks"].items():
            event = self.schema(entry["post"]["requestBody"]["content"]["application/json"]["schema"]["$ref"])
            cls = classes[name]
            self.assertEqual(set(cls.__annotations__) | {"test"}, set(event["properties"]), name)
            self.assertEqual(cls.__required_keys__, frozenset(event["required"]), name)
            data = self.schema(event["properties"]["data"]["$ref"])
            data_cls = typing.get_type_hints(cls)["data"]
            self.assertEqual(set(typing.get_type_hints(data_cls)), set(data["properties"]), name)
            self.assertEqual(data_cls.__required_keys__, frozenset(data["required"]), name)


if __name__ == "__main__":
    unittest.main()
