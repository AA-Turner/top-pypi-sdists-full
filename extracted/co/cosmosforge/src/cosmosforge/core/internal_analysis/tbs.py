"""Validate evidence before publishing a TBS assessment."""

CATEGORIES = {"inversion", "implementation", "holdout", "interpretation", "reproduction", "design", "other"}
AXES = "ACJGHTVN"
RISKS = ("H1", "H2", "H3", "H4", "H5")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score(value):
    return value is None or type(value) is int and 0 <= value <= 5


def validate(data, evidence):
    require(data["category"] in CATEGORIES, "Unknown TBS category")
    require(data["verdict"] in {"pass", "pass_with_notes", "pending", "repair"}, "Invalid verdict")
    for key in ("summary", "judgments", "recommendation"):
        require(isinstance(data[key], str) and data[key].strip(), f"Missing {key}")
    for group, keys in (("abilities", AXES), ("prompt", ("method", "given", "formal")),
                        ("grader", ("couple", "span", "checks")), ("risks", RISKS)):
        require(set(data[group]) == set(keys), f"Invalid {group} keys")
        for key, field in data[group].items():
            reason = field["evidence"]
            require(isinstance(reason, str) and reason.strip(), f"Missing evidence for {key}")
            if group == "risks":
                a, b = field["severity"], field["confidence"]
                require(score(a) and score(b), f"Invalid risk {key}")
                field["priority"] = None if None in (a, b) else a * b / 5
            else:
                v = field["value"]
                require((v is None or type(v) is int and v >= 0) if key == "checks" else score(v),
                        f"Invalid value for {key}")
    confirmed = any(r["confidence"] == 5 and (r["severity"] or 0) >= 4
                    for r in data["risks"].values())
    require(confirmed == (data["verdict"] == "repair"), "Repair requires confirmed severe harm")
    if not confirmed and evidence.get("baseline", {}).get("status") != "passed":
        data["verdict"] = "pending"
    trials = {t["index"]: t for t in evidence.get("trials", [])}
    require(isinstance(data["events"], list), "Expected events array")
    for item in data["events"]:
        trial = trials.get(item["trial"])
        require(trial and item["step"] in trial["step_ids"],
                f"Unknown trial or step (trial={item['trial']!r}, step={item['step']!r})")
        require(item["kind"] in list("HUSVPER") and isinstance(item["evidence"], str)
                and item["evidence"].strip(), "Invalid trace event")
    return {**data, "schema_version": 1, "source": evidence}


def example():
    def fields(names):
        return {name: {"value": None, "evidence": "..."} for name in names}

    return {"category": "other", "verdict": "pending", "summary": "...", "judgments": "...",
            "recommendation": "...", "prompt": fields(["method", "given", "formal"]),
            "grader": fields(["couple", "span", "checks"]), "abilities": fields(AXES),
            "risks": {risk: {"severity": None, "confidence": None, "evidence": "..."}
                      for risk in RISKS},
            "events": [{"trial": 1, "step": 1, "kind": "V", "evidence": "..."}]}
