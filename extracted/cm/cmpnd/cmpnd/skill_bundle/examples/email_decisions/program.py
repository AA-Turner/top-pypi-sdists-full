import dspy
from dspy.experimental import Noul

Verdict = Noul[(True, "A phishing attempt"), (False, "Legitimate")]


class Phish(dspy.Signature):
    """Classify an email."""

    email: str = dspy.InputField()
    is_phishing: Verdict = dspy.OutputField(desc="Is this email phishing?")


program = dspy.Predict(Phish)
program.set_lm(dspy.LM("typesafe:jev-latest"))
