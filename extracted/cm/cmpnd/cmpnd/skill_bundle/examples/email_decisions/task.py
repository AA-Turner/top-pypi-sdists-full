import dspy


def messages(topics):
    """Each pair differs only in the sender's domain."""
    bodies = [
        "Here is the updated document.",
        "For your records. No response needed.",
        "Attached is the revised version.",
        "The report is now available.",
    ]
    rows = []
    for i, topic in enumerate(topics):
        for domain, phishing in [("redwood.example", False), ("redwood-notices.example", True)]:
            email = f"From: Admin <desk@{domain}>\nSubject: {topic.title()} update\n{bodies[i % len(bodies)]}"
            rows.append(dspy.Example(email=email, is_phishing=phishing).with_inputs("email"))
    return rows


trainset = messages(
    [
        "payroll",
        "invoice",
        "calendar",
        "expense report",
        "team directory",
        "training",
        "benefits",
        "travel",
        "budget",
        "project",
        "timesheet",
        "onboarding",
    ]
)
valset = messages(["contract", "shipment", "support", "pension", "meeting", "reimbursement", "report", "tax form"])


def metric(gold, pred):
    return float(pred.is_phishing.value == gold.is_phishing)
