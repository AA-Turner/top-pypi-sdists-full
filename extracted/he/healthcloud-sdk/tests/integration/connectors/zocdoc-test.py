"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import sdk_client, should_skip
except ImportError:
    from _runner import sdk_client, should_skip

if should_skip("zocdoc"):
    raise SystemExit(0)
conn = sdk_client("zocdoc")
connector = conn

import os
import sys

GREEN = "\033[92m"

RED = "\033[91m"

YELLOW = "\033[93m"

CYAN = "\033[96m"

RESET = "\033[0m"

BOLD = "\033[1m"

PASS = f"{GREEN}✔ PASS{RESET}"

FAIL = f"{RED}✘ FAIL{RESET}"

SKIP = f"{YELLOW}⚠ SKIP{RESET}"


def section(title: str) -> None:
    print(f"\n{BOLD}{CYAN}── {title} {RESET}")


def ok(label: str, detail: str = "") -> None:
    suffix = f"  {detail}" if detail else ""
    print(f"  {PASS}  {label}{suffix}")


def fail(label: str, err: Exception) -> None:
    print(f"  {FAIL}  {label}")
    print(f"         {RED}{err}{RESET}")


def skip(label: str, reason: str) -> None:
    print(f"  {SKIP}  {label} ({reason})")


results: list[str] = []


def record(label: str, passed: bool, detail: str = "") -> None:
    if passed:
        ok(label, detail)
        results.append(f"PASS:{label}")
    else:
        results.append(f"FAIL:{label}")


def main() -> None:
    client_id = os.environ.get("ZOCDOC_CLIENT_ID", "")
    client_secret = os.environ.get("ZOCDOC_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        print(f"{RED}SKIP: ZOCDOC_CLIENT_ID and ZOCDOC_CLIENT_SECRET must be set.{RESET}")
        sys.exit(0)

    mode = os.environ.get("ZOCDOC_MODE", "sandbox")
    conn = sdk_client("zocdoc")
    print(f"\n{BOLD}Zocdoc Live Report — mode={mode}{RESET}")

    section("Auth")
    label = "Obtain OAuth2 access token"
    try:
        tok = conn._get_access_token(force_refresh=True)
        assert tok, "empty token"
        ok(label, f"token prefix={tok[:20]}…")
        results.append(f"PASS:{label}")
    except Exception as e:
        fail(label, e)
        results.append(f"FAIL:{label}")
        print(f"\n{RED}Auth failed — cannot proceed.{RESET}")
        _print_summary()
        sys.exit(1)

    section("Insurance plans")
    label = "get_insurance_plans (page 0, page_size=5)"
    try:
        page = conn.get_insurance_plans(page=0, page_size=5)
        plans = page.get("plans") or []
        assert isinstance(plans, list), "plans not a list"
        ok(label, f"total={page.get('total_count')} returned={len(plans)}")
        results.append(f"PASS:{label}")

        if plans:
            plan_id = plans[0].get("id") or ""
            label2 = f"get_insurance_plan_by_id ({plan_id})"
            try:
                plan = conn.get_insurance_plan_by_id(plan_id)
                assert plan.get("id") == plan_id
                ok(label2, plan.get("name", ""))
                results.append(f"PASS:{label2}")
            except Exception as e:
                fail(label2, e)
                results.append(f"FAIL:{label2}")
    except Exception as e:
        fail(label, e)
        results.append(f"FAIL:{label}")

    section("Schedulable entities")
    label = "get_schedulable_entities (page_size=10)"
    try:
        page = conn.get_schedulable_entities(page=0, page_size=10)
        entities = page.get("schedulable_entities") or []
        ok(label, f"total={page.get('total_count')} returned={len(entities)}")
        results.append(f"PASS:{label}")
    except Exception as e:
        fail(label, e)
        results.append(f"FAIL:{label}")

    label2 = "get_schedulable_entities (recent_changes_72hrs=true)"
    try:
        page = conn.get_schedulable_entities(page=0, page_size=10, recent_changes_72hrs=True)
        ok(label2, f"total={page.get('total_count')}")
        results.append(f"PASS:{label2}")
    except Exception as e:
        fail(label2, e)
        results.append(f"FAIL:{label2}")

    test_npi = os.environ.get("ZOCDOC_TEST_NPI", "")
    section("Providers")
    if not test_npi:
        skip("get_providers_by_npis", "ZOCDOC_TEST_NPI not set")
        skip("get_provider_by_npi", "ZOCDOC_TEST_NPI not set")
        results.append("SKIP:get_providers_by_npis")
        results.append("SKIP:get_provider_by_npi")
    else:
        label = f"get_providers_by_npis ([{test_npi}])"
        try:
            providers = conn.get_providers_by_npis([test_npi])
            assert isinstance(providers, list)
            ok(label, f"count={len(providers)}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

        label = f"get_provider_by_npi ({test_npi})"
        try:
            p = conn.get_provider_by_npi(test_npi)
            assert p is not None
            ok(label, f"name={p.get('first_name', '?')} {p.get('last_name', '?')}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    test_zip = os.environ.get("ZOCDOC_TEST_ZIP_CODE", "")
    section("Provider location search")
    if not test_zip:
        skip("search_provider_locations", "ZOCDOC_TEST_ZIP_CODE not set")
        results.append("SKIP:search_provider_locations")
    else:
        label = f"search_provider_locations (zip={test_zip})"
        try:
            page = conn.search_provider_locations(test_zip, page_size=5)
            locs = page.get("provider_locations") or []
            ok(label, f"total={page.get('total_count')} returned={len(locs)}")
            results.append(f"PASS:{label}")

            if locs:
                pl_id = locs[0].get("provider_location_id", "")
                if pl_id:
                    label2 = f"get_provider_location_by_id ({pl_id})"
                    try:
                        loc = conn.get_provider_location_by_id(pl_id)
                        assert loc.get("provider_location_id") == pl_id
                        ok(label2)
                        results.append(f"PASS:{label2}")
                    except Exception as e:
                        fail(label2, e)
                        results.append(f"FAIL:{label2}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    pl_id = os.environ.get("ZOCDOC_TEST_PROVIDER_LOCATION_ID", "")
    vr_id = os.environ.get("ZOCDOC_TEST_VISIT_REASON_ID", "")
    section("Availability")
    if not pl_id or not vr_id:
        skip(
            "get_multiple_locations_availability",
            "ZOCDOC_TEST_PROVIDER_LOCATION_ID or ZOCDOC_TEST_VISIT_REASON_ID not set",
        )
        results.append("SKIP:get_multiple_locations_availability")
    else:
        label = f"get_multiple_locations_availability ({pl_id})"
        try:
            items = conn.get_multiple_locations_availability([pl_id], vr_id, "new")
            ok(label, f"location_count={len(items)}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    section("Insurance mappings")
    if not pl_id:
        skip("get_provider_location_insurance_mappings", "ZOCDOC_TEST_PROVIDER_LOCATION_ID not set")
        results.append("SKIP:get_provider_location_insurance_mappings")
    else:
        label = f"get_provider_location_insurance_mappings ({pl_id})"
        try:
            mappings = conn.get_provider_location_insurance_mappings(pl_id)
            n_mappings = len(mappings.get("insurance_plan_mappings") or [])
            ok(label, f"mappings={n_mappings}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    section("Appointments")
    label = "list_appointments (page_size=5)"
    try:
        page = conn.list_appointments(page=0, page_size=5)
        appts = page.get("appointments") or []
        ok(label, f"total={page.get('total_count')} returned={len(appts)}")
        results.append(f"PASS:{label}")
    except Exception as e:
        fail(label, e)
        results.append(f"FAIL:{label}")

    appt_id = os.environ.get("ZOCDOC_TEST_APPOINTMENT_ID", "")
    if not appt_id:
        skip("get_appointment_by_id", "ZOCDOC_TEST_APPOINTMENT_ID not set")
        skip("get_appointment_participants", "ZOCDOC_TEST_APPOINTMENT_ID not set")
        results.append("SKIP:get_appointment_by_id")
        results.append("SKIP:get_appointment_participants")
    else:
        label = f"get_appointment_by_id ({appt_id})"
        try:
            appt = conn.get_appointment_by_id(appt_id)
            assert appt.get("appointment_id") == appt_id
            ok(label, f"status={appt.get('appointment_status')}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

        label = f"get_appointment_participants ({appt_id})"
        try:
            participants = conn.get_appointment_participants(appt_id)
            patient = participants.get("patient") or {}
            ok(label, f"patient={patient.get('first_name', '')} {patient.get('last_name', '')}")
            results.append(f"PASS:{label}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    section("Facilities")
    if not test_zip:
        skip("search_facilities", "ZOCDOC_TEST_ZIP_CODE not set")
        results.append("SKIP:search_facilities")
    else:
        label = f"search_facilities (zip={test_zip}, page_size=5)"
        try:
            page = conn.search_facilities(zip_code=test_zip, page_size=5)
            facs = page.get("facilities") or []
            ok(label, f"total={page.get('total_count')} returned={len(facs)}")
            results.append(f"PASS:{label}")

            if facs:
                fac_id = facs[0].get("facility_id", "")
                if fac_id:
                    label2 = f"get_facility_by_id ({fac_id})"
                    try:
                        fac = conn.get_facility_by_id(fac_id)
                        assert fac.get("facility_id") == fac_id
                        ok(label2, fac.get("name", ""))
                        results.append(f"PASS:{label2}")
                    except Exception as e:
                        fail(label2, e)
                        results.append(f"FAIL:{label2}")
        except Exception as e:
            fail(label, e)
            results.append(f"FAIL:{label}")

    _print_summary()


def _print_summary() -> None:
    passed = [r for r in results if r.startswith("PASS:")]
    failed = [r for r in results if r.startswith("FAIL:")]
    skipped = [r for r in results if r.startswith("SKIP:")]
    print(f"\n{BOLD}── Summary ──────────────────────────────────────────────{RESET}")
    print(
        f"  {GREEN}{len(passed)} passed{RESET}, {RED}{len(failed)} failed{RESET}, {YELLOW}{len(skipped)} skipped{RESET}"
    )
    if failed:
        print(f"\n  {RED}Failed:{RESET}")
        for r in failed:
            print(f"    {r[len('FAIL:') :]}")


if __name__ == "__main__":
    main()
