"""
Simple example: Evaluate language detection accuracy.

In this basic example, we use Mistral models to detect the language of
sentences and evaluate the accuracy against ground truth labels.

Expected output: See examples/language_detection/expected_output.txt
"""

import asyncio
from typing import TypedDict

from mistralai.client.models.chatcompletionrequest import ChatCompletionRequestMessage
from mistralai.client.models.usermessage import UserMessage

from examples.utils import initialize_mistral_client
from mistralai.evaluations import Evaluation, Evaluator, Project, ScorerContext, System, TaskContext


class LangItem(TypedDict):
    sentence: str
    groundtruth: str


# Our dataset contains both the input prompts to evaluate and the expected outputs.
dataset: list[LangItem] = [
    {"sentence": "Hello, how are you?", "groundtruth": "English"},
    {"sentence": "Bonjour, comment ça va?", "groundtruth": "French"},
    {"sentence": "Hola, ¿cómo estás?", "groundtruth": "Spanish"},
    {"sentence": "Hallo, wie geht es dir?", "groundtruth": "German"},
    {"sentence": "Ciao, come stai?", "groundtruth": "Italian"},
    {"sentence": "こんにちは、お元気ですか？", "groundtruth": "Japanese"},
    {"sentence": "你好，你好吗？", "groundtruth": "Chinese"},
    {"sentence": "Привет, как дела?", "groundtruth": "Russian"},
    {"sentence": "안녕하세요, 어떻게 지내세요?", "groundtruth": "Korean"},
    {"sentence": "Olá, como você está?", "groundtruth": "Portuguese"},
]


client = initialize_mistral_client()


async def task(ctx: TaskContext) -> str:
    # We must predict the language for the given sentence.
    # We call Mistral API to detect language
    messages: list[ChatCompletionRequestMessage] = [
        UserMessage(
            content=(
                f"What language is this sentence in? Reply with ONLY the language name "
                f"(e.g., English, French, Spanish). Sentence: {ctx.input_record['sentence']}"
            ),
        )
    ]
    response = await client.chat.complete_async(
        model=str(ctx.system.params["model"]),
        messages=messages,
    )
    # Extract the predicted language from the response
    message = response.choices[0].message
    if message is None:
        msg = "Model returned an empty response"
        raise ValueError(msg)
    predicted_language = str(message.content)
    return predicted_language


def scorer(ctx: ScorerContext) -> int:
    # Check if the prediction is equal to the expected output
    groundtruth = ctx.input_record["groundtruth"].lower()
    predicted = str(ctx.output).lower()
    return 1 if groundtruth == predicted else 0


async def main() -> None:
    run = await client.evaluation.run(
        project=Project(name="SDK Examples"),
        evaluation=Evaluation(name="Language Detection Evaluation"),
        system=System(name="mistral-small", params={"model": "mistral-small-latest"}),
        tags=["model:mistral-small"],
        task=task,
        evaluators=[Evaluator(name="accuracy", scorer=scorer)],
        dataset=dataset,
        num_generations=3,  # make 3 predictions per input record to reduce the variance
        local=False,  # Set to True to run evaluation locally without sending data to AI Studio
    )

    run.show(level="generations")
    # Expected output: See examples/language_detection/expected_output.txt


if __name__ == "__main__":
    asyncio.run(main())
