"""Sequential package-method integration test for the Quest connector."""

from __future__ import annotations

import json
import os
import traceback
from pathlib import Path
from typing import Any

try:
    from ._runner import sdk_client, should_skip
except ImportError:
    from _runner import sdk_client, should_skip


VENDOR = "quest"
HERE = Path(__file__).resolve().parent
REPORT_JSON = HERE / "quest_live_test_report.json"
REPORT_MD = HERE / "quest_live_test_report.md"


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[REDACTED]"
            if any(word in key.lower() for word in ("token", "secret", "key", "password"))
            else _redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if hasattr(value, "to_dict"):
        return _redact(value.to_dict())
    return value


def _dump(value: Any, limit: int = 2000) -> str:
    text = json.dumps(_redact(value), default=str)
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def _data(value: Any) -> dict[str, Any]:
    if hasattr(value, "to_dict"):
        value = value.to_dict()
    if isinstance(value, dict):
        nested = value.get("data")
        return nested if isinstance(nested, dict) else value
    return {}


def _sample_oru() -> str:
    return "\r".join(
        [
            "MSH|^~\\&|LABAPP|LABTEST|CLINICAPP|CLINICTEST|20240101120000||ORU^R01|HCSDK001|P|2.5.1",
            "PID|1||LACSNACC001^^^LACSN||SMITH^JOHN||19850315|M",
            "OBR|1|ORD001|FILL001|4544-3^Hematocrit^LN",
            "OBX|1|NM|4544-3^Hematocrit^LN||42|%|35-47|N",
        ]
    )


def main() -> None:
    if should_skip(VENDOR):
        return

    client = sdk_client(VENDOR)
    results: list[dict[str, str]] = []

    def save() -> None:
        REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    def run(name: str, function, *args: Any, **kwargs: Any) -> Any:
        entry = {"method": name, "args": _dump({"args": args, "kwargs": kwargs}, 600)}
        try:
            output = function(*args, **kwargs)
            entry.update(status="OK", response=_dump(output))
            print(f"OK    {name}", flush=True)
            return output
        except Exception as exc:  # Gateway errors are captured in the report.
            entry.update(status="EXCEPTION", response=f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}")
            print(f"EXC   {name} -> {type(exc).__name__}: {exc}", flush=True)
        finally:
            results.append(entry)
            save()
        return None

    def skip(name: str, reason: str) -> None:
        results.append({"method": name, "args": "", "status": "SKIPPED", "response": reason})
        print(f"SKIP  {name} — {reason}", flush=True)
        save()

    account = os.environ.get("HC_QUEST_ACCOUNT", "TEST")
    lab = os.environ.get("HC_QUEST_LAB", "DAL")
    hl7_order = os.environ.get("HC_QUEST_HL7_ORDER", "").strip()

    # Stateless package methods.
    run("get_access_token", client.get_access_token)
    run("clear_token_cache", client.clear_token_cache)
    run("build_results_ack", client.build_results_ack, "HCSDK001", account, lab, ack_code="AA")
    run("process_pushed_result", client.process_pushed_result, _sample_oru())

    # Certified order content is required for the write/order-document methods.
    order_methods = [
        ("submit_order", client.submit_order, (hl7_order,), {}),
        ("get_order_documents", client.get_order_documents, (hl7_order,), {"request_types": ["REQ"]}),
        ("evaluate_abn", client.evaluate_abn, (hl7_order,), {}),
        ("get_requisition", client.get_requisition, (hl7_order,), {}),
        ("evaluate_aoe", client.evaluate_aoe, (hl7_order,), {}),
        ("submit_full_order", client.submit_full_order, (hl7_order,), {}),
    ]
    for name, function, args, kwargs in order_methods:
        if hl7_order:
            run(name, function, *args, **kwargs)
        else:
            skip(name, "HC_QUEST_HL7_ORDER is required; no synthetic order is sent to Quest.")

    hl7_results = run("get_hl7_results", client.get_hl7_results, max_messages=5)
    printable_results = run("get_printable_results", client.get_printable_results, max_messages=5)
    observation_results = run("get_observation_results", client.get_observation_results, max_messages=5)

    def acknowledge_result(name: str, output: Any, function) -> None:
        payload = _data(output)
        request_id = payload.get("request_id")
        rows = payload.get("results") or []
        if request_id and rows:
            messages = [
                {"messageControlId": item.get("message_control_id", "")} for item in rows[:3] if isinstance(item, dict)
            ]
            if messages:
                run(name, function, request_id, messages)
                return
        skip(name, "No real result payload was returned to acknowledge.")

    acknowledge_result("acknowledge_hl7_results", hl7_results, client.acknowledge_hl7_results)
    acknowledge_result("acknowledge_observation_results", observation_results, client.acknowledge_observation_results)

    printable_data = _data(printable_results)
    printable_rows = printable_data.get("results") or []
    if printable_data.get("request_id") and printable_rows and isinstance(printable_rows[0], dict):
        first = printable_rows[0]
        run(
            "acknowledge_printable_results",
            client.acknowledge_printable_results,
            printable_data["request_id"],
            first.get("message_control_id", ""),
            first.get("provider_acct_id", ""),
        )
    else:
        skip("acknowledge_printable_results", "No real printable result was returned to acknowledge.")

    run("request_compendiums", client.request_compendiums)
    run("request_compendiums_on_demand", client.request_compendiums_on_demand, "CDC")
    transaction_id = os.environ.get("HC_QUEST_COMPENDIUM_TRANSACTION_ID", "")
    file_name = os.environ.get("HC_QUEST_COMPENDIUM_FILE_NAME", "")
    for name, function in [
        ("retrieve_compendium", client.retrieve_compendium),
        ("retrieve_and_extract_compendium", client.retrieve_and_extract_compendium),
        ("acknowledge_compendium", client.acknowledge_compendium),
    ]:
        if transaction_id and file_name:
            run(name, function, transaction_id, file_name)
        else:
            skip(name, "HC_QUEST_COMPENDIUM_TRANSACTION_ID and HC_QUEST_COMPENDIUM_FILE_NAME are required.")
    run("sync_compendiums", client.sync_compendiums)

    # REST-style order / results / catalog operations (merged from the former
    # quest_diagnostics connector).
    run("list_test_catalog", client.list_test_catalog)
    quest_order_id = os.environ.get("HC_QUEST_ORDER_ID", "").strip()
    if quest_order_id:
        run("get_results", client.get_results, quest_order_id)
    else:
        skip("get_results", "HC_QUEST_ORDER_ID is required to fetch REST results.")
    quest_patient = os.environ.get("HC_QUEST_ORDER_PATIENT", "").strip()
    if quest_patient:
        try:
            patient = json.loads(quest_patient)
            tests = json.loads(os.environ.get("HC_QUEST_ORDER_TESTS", "[]"))
            physician = json.loads(os.environ.get("HC_QUEST_ORDER_PHYSICIAN", "{}"))
            run("create_order", client.create_order, patient, tests, physician)
        except json.JSONDecodeError as exc:
            skip("create_order", f"Invalid JSON in HC_QUEST_ORDER_* env: {exc}")
    else:
        skip("create_order", "HC_QUEST_ORDER_PATIENT/TESTS/PHYSICIAN are required to place a REST order.")

    ok = sum(item["status"] == "OK" for item in results)
    lines = [
        "# Quest SDK Integration Test Report (REST + HL7)",
        "",
        f"Result: **{ok}/{len(results)}** package-method calls returned success.",
        "",
        "| Method | Status |",
        "| --- | --- |",
        *[f"| `{item['method']}` | {item['status']} |" for item in results],
    ]
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nDONE: {ok}/{len(results)} OK — {REPORT_JSON}  {REPORT_MD}", flush=True)


if __name__ == "__main__":
    main()
