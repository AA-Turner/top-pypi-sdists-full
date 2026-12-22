"""Deploy an outer program with a durable page and a short-lived answer."""

from typing import Annotated, TypedDict

import dspy
from pydantic import Field

import cmpnd


class Report(dspy.Signature):
    page: Annotated[str, cmpnd.preview.Durable, Field(json_schema_extra={"contentMediaType": "text/html"})] = (
        dspy.OutputField()
    )
    answer: str = dspy.OutputField()
    scratch: str = dspy.OutputField()


class Reply(TypedDict):
    page: Annotated[str, cmpnd.preview.Durable]
    answer: str


def greet(name: str = "world") -> str:
    return f"Hello, {name}!"


class Render(dspy.Module):
    def forward(self, question: str) -> Report:
        return dspy.Prediction(page=f"<b>{question}</b>", answer=question, scratch="private")

    def ask(self, question: str) -> Reply | cmpnd.preview.Error:
        if not question:
            return cmpnd.preview.Error(422, {"code": "empty_question"})
        if question == "crash":
            raise RuntimeError("private diagnostic")
        report = self(question=question)
        return Reply(answer=report.answer, page=report.page)


if __name__ == "__main__":
    render = Render()
    program = cmpnd.Program(
        "private-report",
        module=render,
        lm=dspy.LM("openai/stub"),
        routes=[
            cmpnd.preview.Route.get("/", cmpnd.preview.latest("page")),
            cmpnd.preview.Route.get("/pages", cmpnd.preview.history("page", limit=1)),
            cmpnd.preview.Route.get("/greet", greet),
            cmpnd.preview.Route.post("/ask", render.ask),
        ],
    )
    with cmpnd.Client() as client:
        print(client.deploy_program(program).deployment_id)
