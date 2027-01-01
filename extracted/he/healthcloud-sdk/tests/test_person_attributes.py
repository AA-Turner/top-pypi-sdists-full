from healthcloud.clients.person import PersonClient
from healthcloud.models.generated.auth import RegisterPatientRequest
from healthcloud.models.generated.person import RegisterPersonRequest


def test_person_attributes_use_id_routes_and_preserve_json_values(monkeypatch):
    client = PersonClient("dev", tenant_id="tenant", access_token="token")
    calls = {}
    attributes = {
        "source": "sdk",
        "verified": True,
        "score": 7,
        "nullable": None,
        "tags": ["a"],
        "nested": {"enabled": False},
    }

    def fake_get(path, **kwargs):
        calls["get"] = path
        return attributes

    def fake_patch(path, **kwargs):
        calls["patch"] = path
        calls["json"] = kwargs["json"]
        return attributes

    monkeypatch.setattr(client, "get", fake_get)
    monkeypatch.setattr(client, "patch", fake_patch)

    assert client.get_attributes("person-abc") == attributes
    assert client.update_attributes("person-abc", attributes) == attributes
    assert calls == {
        "get": "/persons/person-abc/attributes",
        "patch": "/persons/person-abc/attributes",
        "json": attributes,
    }


def test_registration_models_preserve_json_null_inside_attributes():
    attributes = {
        "string": "value",
        "boolean": True,
        "number": 4.5,
        "nullable": None,
        "array": ["short", 2],
        "nested": {"enabled": False, "nullable": None},
    }

    patient = RegisterPatientRequest(
        first_name="A",
        last_name="Patient",
        email="patient@example.com",
        password="password",
        date_of_birth="2000-01-01",
        attributes=attributes,
    )
    person = RegisterPersonRequest(
        first_name="A",
        last_name="Person",
        email="person@example.com",
        password="password",
        date_of_birth="2000-01-01",
        person_type="caregiver",
        attributes=attributes,
    )

    assert patient.to_dict()["attributes"] == attributes
    assert person.to_dict()["attributes"] == attributes
    assert "sex_at_birth" not in patient.to_dict()
    assert "sex_at_birth" not in person.to_dict()
