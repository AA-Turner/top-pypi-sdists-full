import json

import httpx

from healthcloud.clients.patient import PatientClient


def test_patient_metadata_outcome_and_wrong_state():
    flags = {"harness_test_flag": False, "harness_sentinel": True}
    attrs = {"harness_test_attribute": "before", "harness_sentinel": "keep"}

    def reply(request):
        nonlocal flags, attrs
        if request.url.path == "/patients/flags":
            if request.method == "PATCH":
                flags = {**flags, **json.loads(request.content)}
            return httpx.Response(200, json=flags)
        if request.url.path == "/patients/attributes":
            if request.method == "PATCH":
                attrs = {**attrs, **json.loads(request.content)}
            return httpx.Response(200, json=attrs)
        return httpx.Response(404)

    client = PatientClient("dev", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(reply))
    try:
        original_flags = client.get_flags()
        original_attrs = client.get_attributes()
        assert "harness_test_flag" in original_flags and "harness_test_attribute" in original_attrs
        assert client.update_flags({"harness_test_flag": True})["harness_sentinel"] is True
        assert client.update_attributes({"harness_test_attribute": "after"})["harness_sentinel"] == "keep"
    finally:
        client.update_flags({"harness_test_flag": False})
        client.update_attributes({"harness_test_attribute": "before"})
        client.close()
        assert client._client.is_closed


def test_patient_metadata_failure_releases_owned_resources():
    calls = []

    def reply(request):
        calls.append(request.method)
        return httpx.Response(200, json={"harness_test_flag": False, "harness_sentinel": True})

    client = PatientClient("dev", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(reply))
    try:
        original = client.get_flags()
        try:
            client.update_flags({"harness_test_flag": True})
            raise AssertionError("synthetic readback failure")
        finally:
            client.update_flags({"harness_test_flag": original["harness_test_flag"]})
    except AssertionError:
        pass
    finally:
        client.close()
    assert calls == ["GET", "PATCH", "PATCH"] and client._client.is_closed
