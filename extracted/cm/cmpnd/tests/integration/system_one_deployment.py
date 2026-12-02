"""A program whose own LM is a System One model, as a user writes one for a laptop.

`serve/ci/hosted_worker_stack.py` deploys this file with `cmpnd deploy` on a credential
that serves `system_one`, executes it once, and checks that the call reached the stand-in
over System One with the model's provider segment dropped. The model is the stand-in's
System One model under DSPy 3.5's `typesafe:` provider, and the stack's
`SYSTEM_ONE_DEPLOYMENT_MODEL` names the same string.

DSPy asks a System One model one question per output field, so the bool output needs a
`desc`: it is the question's instructions.
"""

import dspy


class AboutCooking(dspy.Signature):
    """Say whether the text is about cooking."""

    text: str = dspy.InputField()
    about_cooking: bool = dspy.OutputField(desc="Whether the text is about cooking.")


dspy.configure(lm=dspy.LM("typesafe:fake-judge"))
program = dspy.Predict(AboutCooking)
