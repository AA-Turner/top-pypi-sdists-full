"""Convert the model you have into the package the platform accepts.

The family interface and discovery are in :mod:`tracebloc.convert.interfaces`;
the families themselves are the modules of :mod:`tracebloc.convert.families`.
:func:`convert` runs the conversion order (:mod:`tracebloc.convert.gate`),
:mod:`tracebloc.convert.package` writes the package and
:mod:`tracebloc.convert.report` its ``tracebloc_conversion.json``.
"""

from tracebloc.convert.interfaces import (
    ComparedOutput,
    ConversionInput,
    ConversionRefusedError,
    ConverterWiringError,
    Family,
    GeneratedFile,
    GeneratedPackage,
    Proof,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    UseCaseTask,
    ValueSource,
    discover_families,
)
from tracebloc.convert.gate import (
    Acceptance,
    CheckStatus,
    ConversionOutcome,
    Layer,
    convert,
)
from tracebloc.convert.weights import convert_weights

__all__ = [
    "Acceptance",
    "CheckStatus",
    "ComparedOutput",
    "ConversionInput",
    "ConversionOutcome",
    "ConversionRefusedError",
    "ConverterWiringError",
    "Family",
    "GeneratedFile",
    "GeneratedPackage",
    "Layer",
    "Proof",
    "Provenance",
    "Recognition",
    "RefusalCause",
    "SourcedValue",
    "UseCaseTask",
    "ValueSource",
    "convert",
    "convert_weights",
    "discover_families",
]
