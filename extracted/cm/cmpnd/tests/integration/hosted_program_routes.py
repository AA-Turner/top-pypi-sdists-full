"""Deploy an outer program with a durable page and a short-lived answer."""

from typing import Annotated

import dspy
from pydantic import Field

import cmpnd


class Report(dspy.Signature):
    page: Annotated[str, cmpnd.preview.Durable, Field(json_schema_extra={"contentMediaType": "text/html"})] = (
        dspy.OutputField()
    )
    answer: str = dspy.OutputField()
    scratch: str = dspy.OutputField()


class Render(dspy.Module):
    def forward(self, question: str) -> Report:
        return dspy.Prediction(page=f"<b>{question}</b>", answer=question, scratch="private")


if __name__ == "__main__":
    program = cmpnd.Program(
        "private-report",
        module=Render(),
        lm=dspy.LM("openai/stub"),
        routes=[
            cmpnd.preview.Route.get("/", output=cmpnd.preview.latest("page")),
            cmpnd.preview.Route.get("/pages", output=cmpnd.preview.history("page", limit=1)),
            cmpnd.preview.Route.post("/ask", inputs=["question"], output="answer"),
        ],
    )
    with cmpnd.Client() as client:
        print(client.deploy_program(program).deployment_id)
