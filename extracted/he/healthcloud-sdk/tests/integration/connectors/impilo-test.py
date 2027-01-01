"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("impilo"):
    raise SystemExit(0)
conn = sdk_client("impilo")
connector = conn

import json
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

import requests

REPORT_FILE = str(Path(__file__).resolve().parent / "impilo_live_test_report.json")

API_KEY = config_value("IMPILO_API_KEY", "ImpiloAPIKey")


class Reporter:
    def __init__(self):
        self.steps: list[dict] = []
        self._ctx: dict = {}

    def ctx(self, key: str, default=None):
        return self._ctx.get(key, default)

    def set(self, key: str, value):
        self._ctx[key] = value

    def step(self, label: str, fn, *, mapping: str = "live", skip_reason: str = "", skip_http: tuple[int, ...] = ()):
        if skip_reason:
            self.steps.append({"label": label, "status": "skip", "reason": skip_reason, "mapping": mapping})
            print(f"  SKIP  {label}: {skip_reason}")
            return None
        try:
            result = fn()
            snippet = result if not isinstance(result, bytes) else f"<{len(result)} bytes>"
            self.steps.append({"label": label, "status": "pass", "mapping": mapping, "snippet": _trim(snippet)})
            print(f"  PASS  {label}")
            return result
        except requests.HTTPError as exc:
            response = exc.response
            status_code = getattr(response, "status_code", None)
            body = (getattr(response, "text", "") or "").strip()
            if status_code in skip_http:
                reason = f"vendor returned HTTP {status_code}"
                self.steps.append(
                    {
                        "label": label,
                        "status": "skip",
                        "reason": reason,
                        "mapping": mapping,
                        "response": body,
                    }
                )
                print(f"  SKIP  {label}: {reason}")
                return None
            self.steps.append(
                {
                    "label": label,
                    "status": "fail",
                    "mapping": mapping,
                    "error": str(exc),
                    "response": body,
                    "traceback": traceback.format_exc(),
                }
            )
            print(f"  FAIL  {label}: HTTP {status_code}: {body[:300]}")
            return None
        except Exception as exc:
            self.steps.append(
                {
                    "label": label,
                    "status": "fail",
                    "mapping": mapping,
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                }
            )
            print(f"  FAIL  {label}: {exc}")
            return None

    def write_report(self):
        total = len(self.steps)
        passed = sum(1 for s in self.steps if s["status"] == "pass")
        failed = sum(1 for s in self.steps if s["status"] == "fail")
        skipped = sum(1 for s in self.steps if s["status"] == "skip")
        report = {
            "generated_at": datetime.now(UTC).isoformat(),
            "summary": {"total": total, "passed": passed, "failed": failed, "skipped": skipped},
            "steps": self.steps,
        }
        with open(REPORT_FILE, "w") as f:
            json.dump(report, f, indent=2, default=str)
        print(f"\nReport: {passed}/{total} passed, {failed} failed, {skipped} skipped -> {REPORT_FILE}")
        return report


def _trim(v, max_len: int = 500) -> str:
    s = json.dumps(v, default=str)
    return s[:max_len] + "..." if len(s) > max_len else s


def main():
    if not API_KEY:
        print("ERROR: IMPILO_API_KEY env var not set. Exiting.")
        sys.exit(1)

    r = Reporter()
    conn = sdk_client("impilo")

    print("\n=== Wave 1: Read-only catalogue / list endpoints ===")

    r.step("list_items (page 0, size 5)", lambda: conn.list_items(page=0, size=5))
    r.step("list_kits (page 0, size 5)", lambda: conn.list_kits(page=0, size=5))

    r.step("list_patients (page 0, size 5)", lambda: conn.list_patients(page=0, size=5))
    r.step("list_devices (page 0, size 5)", lambda: conn.list_devices(page=0, size=5))

    patient_id: int | None = None
    external_patient_id: str | None = None
    patients_raw = None
    try:
        patients_raw = conn.list_patients(page=0, size=5)
        content = patients_raw.get("content") or []
        if content:
            patient_id = content[0].get("id")
            external_patient_id = content[0].get("external_identifier")
            r.set("patient_id", patient_id)
    except Exception:
        pass

    print("\n=== Wave 2: Patient detail ===")

    if patient_id:
        r.step("get_patient", lambda: conn.get_patient(patient_id))
    else:
        r.step("get_patient", lambda: None, skip_reason="no existing patient_id from list")

    print("\n=== Wave 3: Device detail ===")

    device_id: int | None = None
    try:
        devs = conn.list_devices(page=0, size=5)
        content = devs.get("content") or []
        if content:
            device_id = content[0].get("id")
            r.set("device_id", device_id)
    except Exception:
        pass

    if device_id:
        r.step("get_device", lambda: conn.get_device(device_id))
    else:
        r.step("get_device", lambda: None, skip_reason="no existing device_id from list")

    ext_id = None
    if device_id:
        try:
            dev = conn.get_device(device_id)
            ext_id = dev.get("external_identifier")
        except Exception:
            pass

    if ext_id:
        r.step("validate_device", lambda: conn.validate_device(ext_id))
    else:
        r.step("validate_device", lambda: None, skip_reason="no external_identifier available")

    print("\n=== Wave 4: Kit detail ===")

    kit_id: int | None = None
    try:
        kits = conn.list_kits(page=0, size=5)
        content = kits.get("content") or []
        if content:
            kit_id = content[0].get("id")
    except Exception:
        pass

    if kit_id:
        r.step("get_kit", lambda: conn.get_kit(kit_id))
    else:
        r.step("get_kit", lambda: None, skip_reason="no existing kit_id from list")

    print("\n=== Wave 5: Order list ===")

    order_id: int | None = None
    try:
        orders = conn.list_orders(
            page=1,
            size=5,
            **(
                {"external_patient_id": [external_patient_id]}
                if external_patient_id
                else ({"patient_id": patient_id} if patient_id else {})
            ),
        )
        content = orders.get("content") or []
        if content:
            order_id = content[0].get("id")
    except Exception:
        pass

    r.step(
        "list_orders (page 1, size 5)",
        lambda: conn.list_orders(
            page=1,
            size=5,
            **(
                {"external_patient_id": [external_patient_id]}
                if external_patient_id
                else ({"patient_id": patient_id} if patient_id else {})
            ),
        ),
    )

    if order_id:
        r.step("get_order", lambda: conn.get_order(order_id))
        r.step("get_order_summary (binary PDF)", lambda: conn.get_order_summary(order_id), mapping="inferred")
    else:
        r.step("get_order", lambda: None, skip_reason="no order_id from list")
        r.step("get_order_summary", lambda: None, skip_reason="no order_id")

    print("\n=== Wave 6: Readings ===")

    kw = {"patient_id": patient_id, "page": 0, "size": 5} if patient_id else {"page": 0, "size": 5}

    r.step("list_blood_pressure_readings", lambda: conn.list_blood_pressure_readings(**kw))
    r.step("list_blood_glucose_readings", lambda: conn.list_blood_glucose_readings(**kw))
    r.step("list_blood_oxygen_readings", lambda: conn.list_blood_oxygen_readings(**kw))
    r.step("list_weight_readings", lambda: conn.list_weight_readings(**kw))
    r.step("list_temperature_readings", lambda: conn.list_temperature_readings(**kw))
    r.step("list_heart_rate_readings", lambda: conn.list_heart_rate_readings(**kw))
    r.step("list_spirometry_readings", lambda: conn.list_spirometry_readings(**kw), skip_http=(404,))

    print("\n=== Wave 7: Clinical Notes ===")

    note_id: int | None = None
    try:
        notes = conn.list_clinical_notes(page=0, size=5, **({"patient_id": [patient_id]} if patient_id else {}))
        content = notes.get("content") or []
        if content:
            note_id = content[0].get("id")
    except Exception:
        pass

    r.step("list_clinical_notes", lambda: conn.list_clinical_notes(page=0, size=5))

    if note_id:
        r.step("get_clinical_note", lambda: conn.get_clinical_note(note_id))
    else:
        r.step("get_clinical_note", lambda: None, skip_reason="no clinical_note_id from list")

    print("\n=== Wave 8: Inventory ===")

    r.step("list_site_inventory", lambda: conn.list_site_inventory(page=0, size=5), mapping="inferred")
    r.step("list_kit_inventory", lambda: conn.list_kit_inventory(page=0, size=5), mapping="inferred")

    print("\n=== Wave 9: Procurement ===")

    procurement_id: int | None = None
    procs = None
    try:
        procs = conn.list_procurements(page=0, size=5)
        content = procs.get("content") or []
        if content:
            procurement_id = content[0].get("id")
    except Exception:
        pass

    r.step("list_procurements", lambda: conn.list_procurements(page=0, size=5), mapping="inferred")

    procurement_status = ""
    if isinstance(procs, dict) and procs.get("content"):
        procurement_status = str(procs["content"][0].get("current_status", "")).lower()

    if procurement_id and procurement_status in {"uploaded", "completed", "received"}:
        r.step(
            "fetch_procurement_document (binary)",
            lambda: conn.fetch_procurement_document(procurement_id),
            mapping="inferred",
        )
    else:
        r.step(
            "fetch_procurement_document",
            lambda: None,
            skip_reason=(
                "no procurement with an uploaded document is available"
                if procurement_id
                else "no procurement_id from list"
            ),
        )

    print("\n=== Wave 10: Item detail ===")

    item_id: int | None = None
    try:
        items = conn.list_items(page=0, size=5)
        content = items.get("content") or []
        if content:
            item_id = content[0].get("id")
    except Exception:
        pass

    if item_id:
        r.step("get_item", lambda: conn.get_item(item_id))
    else:
        r.step("get_item", lambda: None, skip_reason="no item_id from list")

    print("\n=== Writing report ===")
    r.write_report()


if __name__ == "__main__":
    main()
