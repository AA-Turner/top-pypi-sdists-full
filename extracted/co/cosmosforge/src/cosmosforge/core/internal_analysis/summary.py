"""Aggregate completed assessments with explicit denominators."""

from collections import Counter, defaultdict


def summarize(tasks):
    verdicts, categories, traces = Counter(), Counter(), Counter()
    axes, risks = defaultdict(Counter), defaultdict(Counter)
    events = trials = 0
    for task in tasks:
        for check in task.get("checks", []):
            data = (check.get("harbor_report") or {}).get("tbs")
            if not data:
                continue
            verdicts[data["verdict"]] += 1
            categories[data["category"]] += 1
            traces[data["source"]["trace_status"]] += 1
            events += len(data["events"])
            trials += len(data["source"]["trials"])
            for name, field in data["abilities"].items():
                value = field["value"]
                axes[name]["unknown" if value is None else str(value)] += 1
            for name, field in data["risks"].items():
                confidence = field["confidence"]
                key = ("unknown" if confidence is None else "confirmed" if confidence == 5
                       else "suspected" if confidence else "cleared")
                risks[name][key] += 1
    return dict(analyzed=sum(verdicts.values()), verdicts=dict(verdicts), categories=dict(categories),
                traces=dict(traces), events=events, trials=trials, abilities=dict(axes), risks=dict(risks))
