"""Guard against Pydantic models shipping with a placeholder serializer.

A model whose annotations forward-reference a class defined later in the module is
left incomplete by Pydantic until something triggers a rebuild. Until then its
``__pydantic_serializer__`` is a ``MockValSer``, and serialising an instance by type
inference blows up with ``TypeError: 'MockValSer' object is not an instance of
'SchemaSerializer'``. That is what run evaluators hit when a worker process decoded
the payload through a ``TypeAdapter`` (which does not rebuild the class) and the SDK
then serialised the activity arguments for tracing and event publication.
"""

import inspect
import subprocess
import sys

import pydantic_core
from pydantic import BaseModel
from pydantic._internal._mock_val_ser import MockValSer

import mistralai.evaluations.models as models


def test_no_model_ships_with_a_placeholder_serializer() -> None:
    incomplete = [
        name
        for name, obj in vars(models).items()
        if inspect.isclass(obj)
        and issubclass(obj, BaseModel)
        and obj is not BaseModel
        and isinstance(obj.__dict__.get("__pydantic_serializer__"), MockValSer)
    ]
    assert not incomplete, (
        f"{incomplete} are not fully defined; add them to the model_rebuild() loop at the bottom of models.py"
    )


def test_run_evaluator_context_serializes_after_type_adapter_decoding() -> None:
    """A process that only ever decodes the payload must still be able to serialize it.

    Runs in a subprocess so the check is not masked by another test having already
    constructed these models and triggered the lazy rebuild.
    """
    script = """
import pydantic_core
from pydantic import TypeAdapter
from mistralai.evaluations.models import RunEvaluatorContext

payload = {
    "records": [
        {
            "input": {"text": "hi"},
            "output": {"input_record": {"text": "hi"}, "generations": []},
        }
    ],
    "statistics": {},
    "metadata": {},
}
context = TypeAdapter(RunEvaluatorContext).validate_python(payload)
pydantic_core.to_json([context])
pydantic_core.to_json(context.records)
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_run_evaluator_record_serializes_by_inference() -> None:
    record = models.RunEvaluatorRecord.model_construct(
        input={"text": "hi"},
        output=models.EvaluationRunRecord.model_construct(input_record={"text": "hi"}, generations=[]),
    )
    assert pydantic_core.to_json([record])
