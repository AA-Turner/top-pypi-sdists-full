"""Copy into a workspace as account.py, then run with the connection's proxy permission.

segmentstream exec --connection twilio -- python account.py

This example prints phone numbers and costs. Run it privately. Only fields needed by the
report leave the HTTP clients. Missing permissions and incomplete lists stay unknown (null).
"""

import json
import re
from urllib.parse import parse_qs, urlsplit

import httpx

import segmentstream as s


def read(client, path, **params):
    try:
        response = client.get(path, params=params)
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}
    except (httpx.HTTPError, RuntimeError, ValueError):
        return {}


def pages(client, path, field, **params):
    rows = []
    seen = set()
    cursor = {}
    for page in range(100):
        data = read(client, path, PageSize=100, **params, **cursor)
        items = data.get(field)
        if not isinstance(items, list) or not all(isinstance(row, dict) for row in items):
            return None
        rows.extend(items)
        meta = data.get("meta")
        link = (
            meta.get("next_page_url", "")
            if isinstance(meta, dict)
            else data.get("next_page_uri", "")
        )
        if link is None:
            return rows
        # Keep the declared account, API and filters. Never follow a URL from a response.
        if not isinstance(link, str):
            return None
        try:
            tokens = parse_qs(urlsplit(link).query).get("PageToken", [])
        except ValueError:
            return None
        if len(tokens) != 1 or tokens[0] in seen or len(tokens[0]) > 2048:
            return None
        seen.add(tokens[0])
        cursor = {"Page": page + 1, "PageToken": tokens[0]}
    return None


def money(amount, unit):
    if not isinstance(amount, str) or not re.fullmatch(r"-?\d+(?:\.\d+)?", amount):
        return None
    if not isinstance(unit, str) or not re.fullmatch(r"[a-zA-Z]{3}", unit):
        return None
    return f"{amount} {unit.upper()}"


def total_price(data):
    records = data.get("usage_records")
    if not isinstance(records, list) or len(records) != 1:
        return None
    total = records[0]
    if not isinstance(total, dict) or total.get("category") != "totalprice":
        return None
    return money(total.get("price"), total.get("price_unit"))


def sender_status(senders):
    if senders is None:
        return None
    statuses = {}
    for sender in senders:
        identifier = sender.get("sender_id")
        status = sender.get("status")
        if not isinstance(identifier, str) or not identifier.startswith("whatsapp:+"):
            return None
        if not isinstance(status, str) or not status or identifier in statuses:
            return None
        statuses[identifier] = status
    return statuses


def phones(numbers, statuses):
    if numbers is None:
        return None
    result = []
    for item in numbers:
        number = item.get("phone_number")
        if not isinstance(number, str) or not number:
            return None
        capabilities = item.get("capabilities")
        capabilities = capabilities if isinstance(capabilities, dict) else {}
        voice = capabilities.get("voice")
        sms = capabilities.get("sms", capabilities.get("SMS"))
        result.append(
            {
                "number": number,
                "voice": voice if isinstance(voice, bool) else None,
                "sms": sms if isinstance(sms, bool) else None,
                "whatsapp_sender": (
                    statuses.get("whatsapp:" + number, "not listed")
                    if statuses is not None
                    else None
                ),
            }
        )
    return result


def account(connection):
    with connection.get_http_client() as api:
        numbers = pages(api, "/IncomingPhoneNumbers.json", "incoming_phone_numbers")
        funds = read(api, "/Balance.json")
        usage = read(api, "/Usage/Records/ThisMonth.json", Category="totalprice")
    statuses = None
    if numbers:
        with connection.get_http_client(api="messaging") as messaging:
            statuses = sender_status(pages(messaging, "/Senders", "senders", Channel="whatsapp"))
    return {
        "numbers": phones(numbers, statuses),
        "balance": money(funds.get("balance"), funds.get("currency")),
        "usage_this_month": total_price(usage),
    }


if __name__ == "__main__":
    report = account(s.get_connection("twilio"))
    if all(value is None for value in report.values()):
        raise SystemExit("No Twilio data available. Check connection access and credentials.")
    print(json.dumps(report, indent=2))
