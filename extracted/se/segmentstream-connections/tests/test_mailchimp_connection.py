import pytest
from pydantic import ValidationError

from segmentstream_connections import MailchimpConnection, Secret
from segmentstream_connections._inspection import connections_manifest


def test_mailchimp_connection_needs_only_a_key_and_declares_its_webhook_secret() -> None:
    connection = MailchimpConnection(key="mailchimp")

    assert connections_manifest((connection,))["connections"] == [
        {
            "type": "managed",
            "key": "mailchimp",
            "name": "Mailchimp",
            "provider": "mailchimp",
            "application": "segmentstream",
            "scopes": [],
            "verification": [
                {
                    "field": "webhook_signing_secret",
                    "secret": {
                        "type": "owned_secret",
                        "name": (
                            "connection-d56d16d88324bdc4f441ca0a834e9250-webhook-signing-secret"
                        ),
                        "label": "Webhook signing secret",
                        "description": (
                            "Shown once when you create an audience webhook with signing on in "
                            "Mailchimp. Only a webhook that names this connection reads it."
                        ),
                    },
                }
            ],
        }
    ]


def test_mailchimp_connection_requests_no_scopes() -> None:
    with pytest.raises(ValidationError):
        MailchimpConnection(key="mailchimp", scopes=("audiences",))


def test_mailchimp_connection_may_authorize_through_the_workspaces_own_app() -> None:
    connection = MailchimpConnection(key="mailchimp", application="own")

    assert connections_manifest((connection,))["connections"][0]["application"] == "own"


def test_mailchimp_connection_may_refuse_every_write() -> None:
    connection = MailchimpConnection(key="mailchimp", read_only=True)

    assert connections_manifest((connection,))["connections"][0]["readOnly"] is True


@pytest.mark.parametrize("field", ["apis", "headers", "token_url", "data_center"])
def test_mailchimp_connection_fixes_its_endpoints(field: str) -> None:
    with pytest.raises(ValidationError):
        MailchimpConnection.model_validate({"key": "mailchimp", field: "https://example.com/"})


@pytest.mark.parametrize("name", ["client_secret", "Webhook", "webhook__secret"])
def test_mailchimp_connection_names_verification_values_apart(name: str) -> None:
    with pytest.raises(ValidationError):
        MailchimpConnection(key="mailchimp", verification={name: Secret(label="Secret")})
