# This file is auto-generated. Do not edit it manually.

from telesign.score_routes import ROUTES


def test_submit_email_address_for_email_intelligence_route_metadata():
    route = ROUTES["submitEmailAddressForEmailIntelligence"]
    assert route["method"] == "POST"
    assert route["path"] == "/intelligence/email"
    assert "email_address" in route["parameters"]
    assert route["parameters"]["email_address"]["required"] is True
    assert "account_lifecycle_event" in route["parameters"]
    assert route["parameters"]["account_lifecycle_event"]["required"] is True
    assert "account_id" in route["parameters"]
    assert route["parameters"]["account_id"]["required"] is False
    assert "phone_number" in route["parameters"]
    assert route["parameters"]["phone_number"]["required"] is False
    assert "device_id" in route["parameters"]
    assert route["parameters"]["device_id"]["required"] is False
    assert "external_id" in route["parameters"]
    assert route["parameters"]["external_id"]["required"] is False
    assert "originating_ip" in route["parameters"]
    assert route["parameters"]["originating_ip"]["required"] is False


