"""Typed decoder for authoritative deployment artifact metadata."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal, TypeAlias, cast

from . import field_types

SCHEMA_VERSION = 2

JSONScalar: TypeAlias = str | int | float | bool | None
JSONValue: TypeAlias = JSONScalar | list["JSONValue"] | dict[str, "JSONValue"]

ArtifactKind: TypeAlias = Literal["source", "derived"]
SourceFormat: TypeAlias = Literal["authored", "notebook", "legacy"]
InterfaceStatus: TypeAlias = Literal["known", "unknown"]
InterfaceProvenance: TypeAlias = Literal["inspected", "declared", "preserved"]
ProvenanceKind: TypeAlias = Literal[
    "kernel_inspection",
    "source_declaration",
    "serve_preservation",
]
DeploymentSignatureStatus: TypeAlias = Literal["available", "unavailable"]
DeploymentSignatureUnavailableReason: TypeAlias = Literal[
    "not_inspected",
    "artifact_unavailable",
    "unsupported_version",
]

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SOURCE_FORMATS = frozenset(("authored", "notebook", "legacy"))
_INTERFACE_PROVENANCE = frozenset(("inspected", "declared", "preserved"))
_INTERFACE_KEYS = frozenset(
    ("status", "provenance", "signature_name", "inputs", "outputs", "reason", "outputs_open", "definitions")
)
_PROVENANCE_KINDS = frozenset(("kernel_inspection", "source_declaration", "serve_preservation"))
_SIGNATURE_UNAVAILABLE_REASONS = frozenset(("not_inspected", "artifact_unavailable", "unsupported_version"))
_MISSING = object()

#: How a field schema or a definition points at a named class in its
#: interface's definitions.
DEFINITION_REF = "#/$defs/"
#: JSON Schema keywords whose values are data, so a ``$ref`` key inside one is a
#: value the user wrote rather than a reference.


class DeploymentMetadataError(ValueError):
    """The value does not satisfy the deployment metadata contract."""


class UnsupportedDeploymentMetadataVersion(DeploymentMetadataError):
    """The metadata uses a newer schema that this SDK cannot interpret."""

    def __init__(self, version: int) -> None:
        self.version = version
        super().__init__(f"unsupported deployment metadata schema_version {version}")


def _object(value: object, path: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise DeploymentMetadataError(f"{path} must be an object")
    if any(not isinstance(key, str) for key in value):
        raise DeploymentMetadataError(f"{path} must have string keys")
    return dict(value)


def _required(value: Mapping[str, Any], key: str, path: str) -> Any:
    if key not in value:
        raise DeploymentMetadataError(f"{path}.{key} is required")
    return value[key]


def _string(value: object, path: str, *, nonempty: bool = False) -> str:
    if not isinstance(value, str):
        raise DeploymentMetadataError(f"{path} must be a string")
    if nonempty and not value:
        raise DeploymentMetadataError(f"{path} must not be empty")
    return value


def _integer(value: object, path: str, *, minimum: int | None = None) -> int:
    if type(value) is int:
        integer = value
    elif type(value) is float and math.isfinite(value) and value.is_integer():
        integer = int(value)
    else:
        raise DeploymentMetadataError(f"{path} must be an integer")
    if minimum is not None and integer < minimum:
        raise DeploymentMetadataError(f"{path} must be at least {minimum}")
    return integer


def _bool(value: object, path: str) -> bool:
    if not isinstance(value, bool):
        raise DeploymentMetadataError(f"{path} must be a boolean")
    return value


def _enum(value: object, allowed: frozenset[str], path: str) -> str:
    string = _string(value, path)
    if string not in allowed:
        expected = ", ".join(sorted(allowed))
        raise DeploymentMetadataError(f"{path} must be one of: {expected}")
    return string


def _digest(value: object, path: str) -> str:
    digest = _string(value, path)
    if _SHA256_RE.fullmatch(digest) is None:
        raise DeploymentMetadataError(f"{path} must be a lowercase SHA-256 digest")
    return digest


def _clone_json(value: object, path: str) -> JSONValue:
    if value is None or isinstance(value, (str, bool)):
        return value
    if type(value) is int:
        return value
    if type(value) is float:
        number = value
        if not math.isfinite(number):
            raise DeploymentMetadataError(f"{path} must contain finite JSON numbers")
        return number
    if isinstance(value, list):
        return [_clone_json(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise DeploymentMetadataError(f"{path} must have string keys")
        return {cast(str, key): _clone_json(item, f"{path}.{key}") for key, item in value.items()}
    raise DeploymentMetadataError(f"{path} must contain only JSON values")


def _extras(value: Mapping[str, Any], known: frozenset[str], path: str) -> dict[str, JSONValue]:
    return {key: _clone_json(item, f"{path}.{key}") for key, item in value.items() if key not in known}


def _merge(extra: Mapping[str, JSONValue], known: Mapping[str, JSONValue]) -> dict[str, JSONValue]:
    result = deepcopy(dict(extra))
    result.update(deepcopy(dict(known)))
    return result


@dataclass(frozen=True)
class ArtifactBinding:
    kind: ArtifactKind
    source_digest: str
    source_format: SourceFormat
    source_file: str
    entrypoint: str
    candidate_digest: str | None = None
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> ArtifactBinding:
        obj = _object(value, "artifact")
        kind = _enum(_required(obj, "kind", "artifact"), frozenset(("source", "derived")), "artifact.kind")
        candidate_present = "candidate_digest" in obj
        if kind == "source" and candidate_present:
            raise DeploymentMetadataError("artifact.candidate_digest is forbidden for source artifacts")
        if kind == "derived" and not candidate_present:
            raise DeploymentMetadataError("artifact.candidate_digest is required for derived artifacts")

        candidate_digest = _digest(obj["candidate_digest"], "artifact.candidate_digest") if candidate_present else None
        source_format = _enum(
            _required(obj, "source_format", "artifact"),
            _SOURCE_FORMATS,
            "artifact.source_format",
        )
        return cls(
            kind=cast(ArtifactKind, kind),
            source_digest=_digest(_required(obj, "source_digest", "artifact"), "artifact.source_digest"),
            source_format=cast(SourceFormat, source_format),
            source_file=_string(_required(obj, "source_file", "artifact"), "artifact.source_file", nonempty=True),
            entrypoint=_string(_required(obj, "entrypoint", "artifact"), "artifact.entrypoint", nonempty=True),
            candidate_digest=candidate_digest,
            extra=_extras(
                obj,
                frozenset(("kind", "source_digest", "source_format", "source_file", "entrypoint", "candidate_digest")),
                "artifact",
            ),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        known: dict[str, JSONValue] = {
            "kind": self.kind,
            "source_digest": self.source_digest,
            "source_format": self.source_format,
            "source_file": self.source_file,
            "entrypoint": self.entrypoint,
        }
        if self.kind == "derived" or self.candidate_digest is not None:
            known["candidate_digest"] = self.candidate_digest
        encoded = _merge(self.extra, known)
        ArtifactBinding.from_dict(encoded)
        return encoded


@dataclass(frozen=True)
class ModuleIdentity:
    class_name: str
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> ModuleIdentity:
        obj = _object(value, "module")
        return cls(
            class_name=_string(_required(obj, "class_name", "module"), "module.class_name", nonempty=True),
            extra=_extras(obj, frozenset(("class_name",)), "module"),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        encoded = _merge(self.extra, {"class_name": self.class_name})
        ModuleIdentity.from_dict(encoded)
        return encoded


def _reject_present(value: Mapping[str, Any], keys: tuple[str, ...], path: str, owner: str) -> None:
    for key in keys:
        if key in value:
            raise DeploymentMetadataError(f"{path}.{key} is forbidden for {owner}")


def _schema(value: object, path: str) -> dict[str, JSONValue]:
    schema = _clone_json(_object(value, path), path)
    return cast(dict[str, JSONValue], schema)


def _check_refs(schema: JSONValue, definitions: Mapping[str, object], path: str) -> None:
    """Refuse a reference that is not ``#/$defs/<name>`` with ``<name>`` defined.

    A reference is a ``$ref`` or a tagged union's ``discriminator.mapping`` target, as
    :func:`cmpnd.field_types.references` finds them. A value the user wrote, such as a
    ``default``, holds none.
    """
    for where, target in field_types.references(schema, path):
        if not (target.startswith(DEFINITION_REF) and target[len(DEFINITION_REF) :] in definitions):
            raise DeploymentMetadataError(f"{where} {target!r} does not name a definition")


@dataclass(frozen=True)
class ProgramField:
    """One input or output field.

    ``annotation`` is how DSPy spells the field's type in its prompt, such as
    ``list[Citation]``. ``schema`` is the JSON Schema pydantic generates for the
    type. A named class in it is a ``$ref`` into the interface's
    ``definitions``, and ``{}`` accepts any value.
    """

    name: str
    annotation: str
    schema: dict[str, JSONValue]
    description: str | None = None
    prefix: str | None = None
    #: False for an input a caller may omit, because ``forward()`` gives its parameter
    #: a default. None means the document said nothing, which means required.
    required: bool | None = None
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @property
    def is_required(self) -> bool:
        return self.required is not False

    @classmethod
    def from_dict(cls, value: Mapping[str, Any], *, path: str = "field") -> ProgramField:
        obj = _object(value, path)
        description = obj.get("description", _MISSING)
        prefix = obj.get("prefix", _MISSING)
        required = obj.get("required", _MISSING)
        return cls(
            name=_string(_required(obj, "name", path), f"{path}.name", nonempty=True),
            annotation=_string(_required(obj, "annotation", path), f"{path}.annotation", nonempty=True),
            schema=_schema(_required(obj, "schema", path), f"{path}.schema"),
            description=None if description is _MISSING else _string(description, f"{path}.description"),
            prefix=None if prefix is _MISSING else _string(prefix, f"{path}.prefix"),
            required=None if required is _MISSING else _bool(required, f"{path}.required"),
            extra=_extras(obj, frozenset(("name", "annotation", "schema", "description", "prefix", "required")), path),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        known: dict[str, JSONValue] = {
            "name": self.name,
            "annotation": self.annotation,
            "schema": deepcopy(self.schema),
        }
        if self.description is not None:
            known["description"] = self.description
        if self.prefix is not None:
            known["prefix"] = self.prefix
        if self.required is not None:
            known["required"] = self.required
        encoded = _merge(self.extra, known)
        ProgramField.from_dict(encoded)
        return encoded


def _fields(value: object, path: str, definitions: Mapping[str, object]) -> tuple[ProgramField, ...]:
    if not isinstance(value, list):
        raise DeploymentMetadataError(f"{path} must be an array")
    fields = tuple(ProgramField.from_dict(item, path=f"{path}[{index}]") for index, item in enumerate(value))
    names: set[str] = set()
    for index, item in enumerate(fields):
        if item.name in names:
            raise DeploymentMetadataError(f"{path} contains duplicate field name {item.name!r}")
        names.add(item.name)
        _check_refs(item.schema, definitions, f"{path}[{index}].schema")
    return fields


def _definitions(value: object) -> dict[str, dict[str, JSONValue]]:
    obj = _object(value, "interface.definitions")
    definitions = {name: _schema(item, f"interface.definitions.{name}") for name, item in obj.items()}
    for name, definition in definitions.items():
        _check_refs(definition, definitions, f"interface.definitions.{name}")
    return definitions


@dataclass(frozen=True)
class ProgramInterface:
    status: InterfaceStatus
    provenance: InterfaceProvenance
    inputs: tuple[ProgramField, ...] | None = None
    outputs: tuple[ProgramField, ...] | None = None
    signature_name: str | None = None
    reason: str | None = None
    #: True when inspection established the inputs but the program declares no output
    #: fields. ``outputs`` is then empty, and a run returns whatever fields the program
    #: returns. None means the document said nothing, which means false.
    outputs_open: bool | None = None
    #: The named classes the fields' schemas reference, from each name to its
    #: JSON Schema. A known interface always carries it; an unknown one never does.
    definitions: dict[str, dict[str, JSONValue]] | None = None
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @property
    def has_open_outputs(self) -> bool:
        return self.outputs_open is True

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> ProgramInterface:
        obj = _object(value, "interface")
        status = _enum(_required(obj, "status", "interface"), frozenset(("known", "unknown")), "interface.status")
        provenance = cast(
            InterfaceProvenance,
            _enum(
                _required(obj, "provenance", "interface"),
                _INTERFACE_PROVENANCE,
                "interface.provenance",
            ),
        )

        if status == "known":
            if "reason" in obj:
                raise DeploymentMetadataError("interface.reason is forbidden for a known interface")
            signature_name = obj.get("signature_name", _MISSING)
            outputs_open = obj.get("outputs_open", _MISSING)
            definitions = _definitions(_required(obj, "definitions", "interface"))
            outputs = _fields(_required(obj, "outputs", "interface"), "interface.outputs", definitions)
            open_flag = None if outputs_open is _MISSING else _bool(outputs_open, "interface.outputs_open")
            if open_flag and outputs:
                raise DeploymentMetadataError("interface.outputs must be empty when interface.outputs_open is true")
            return cls(
                status="known",
                provenance=provenance,
                inputs=_fields(_required(obj, "inputs", "interface"), "interface.inputs", definitions),
                outputs=outputs,
                definitions=definitions,
                signature_name=None
                if signature_name is _MISSING
                else _string(signature_name, "interface.signature_name"),
                outputs_open=open_flag,
                extra=_extras(
                    obj,
                    _INTERFACE_KEYS,
                    "interface",
                ),
            )

        _reject_present(
            obj,
            ("inputs", "outputs", "signature_name", "outputs_open", "definitions"),
            "interface",
            "an unknown interface",
        )
        return cls(
            status="unknown",
            provenance=provenance,
            reason=_string(_required(obj, "reason", "interface"), "interface.reason", nonempty=True),
            extra=_extras(
                obj,
                _INTERFACE_KEYS,
                "interface",
            ),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        known: dict[str, JSONValue] = {"status": self.status, "provenance": self.provenance}
        if self.status == "known":
            known["inputs"] = None if self.inputs is None else [item.to_dict() for item in self.inputs]
            known["outputs"] = None if self.outputs is None else [item.to_dict() for item in self.outputs]
            if self.signature_name is not None:
                known["signature_name"] = self.signature_name
            if self.outputs_open is not None:
                known["outputs_open"] = self.outputs_open
            known["definitions"] = None if self.definitions is None else cast(JSONValue, deepcopy(self.definitions))
            if self.reason is not None:
                known["reason"] = self.reason
        else:
            known["reason"] = self.reason
            if self.inputs is not None:
                known["inputs"] = [item.to_dict() for item in self.inputs]
            if self.outputs is not None:
                known["outputs"] = [item.to_dict() for item in self.outputs]
            if self.signature_name is not None:
                known["signature_name"] = self.signature_name
            if self.definitions is not None:
                known["definitions"] = cast(JSONValue, deepcopy(self.definitions))
        encoded = _merge(self.extra, known)
        ProgramInterface.from_dict(encoded)
        return encoded


@dataclass(frozen=True)
class MetadataProvenance:
    kind: ProvenanceKind
    version: int
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> MetadataProvenance:
        obj = _object(value, "provenance")
        return cls(
            kind=cast(
                ProvenanceKind,
                _enum(_required(obj, "kind", "provenance"), _PROVENANCE_KINDS, "provenance.kind"),
            ),
            version=_integer(_required(obj, "version", "provenance"), "provenance.version", minimum=1),
            extra=_extras(obj, frozenset(("kind", "version")), "provenance"),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        encoded = _merge(self.extra, {"kind": self.kind, "version": self.version})
        MetadataProvenance.from_dict(encoded)
        return encoded


@dataclass(frozen=True)
class DeploymentArtifactMetadata:
    schema_version: Literal[2]
    artifact: ArtifactBinding
    interface: ProgramInterface
    provenance: MetadataProvenance
    module: ModuleIdentity | None = None
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> DeploymentArtifactMetadata:
        obj = _object(value, "metadata")

        # Dispatch the envelope before reading any version-specific member. A
        # newer writer may use a shape that is invalid under this schema.
        version = _integer(_required(obj, "schema_version", "metadata"), "metadata.schema_version")
        if version > SCHEMA_VERSION:
            raise UnsupportedDeploymentMetadataVersion(version)
        if version != SCHEMA_VERSION:
            raise DeploymentMetadataError(f"metadata.schema_version must be {SCHEMA_VERSION}")

        module_value = obj.get("module", _MISSING)
        return cls(
            schema_version=2,
            artifact=ArtifactBinding.from_dict(_required(obj, "artifact", "metadata")),
            module=None if module_value is _MISSING else ModuleIdentity.from_dict(module_value),
            interface=ProgramInterface.from_dict(_required(obj, "interface", "metadata")),
            provenance=MetadataProvenance.from_dict(_required(obj, "provenance", "metadata")),
            extra=_extras(
                obj,
                frozenset(("schema_version", "artifact", "module", "interface", "provenance")),
                "metadata",
            ),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        known: dict[str, JSONValue] = {
            "schema_version": self.schema_version,
            "artifact": self.artifact.to_dict(),
            "interface": self.interface.to_dict(),
            "provenance": self.provenance.to_dict(),
        }
        if self.module is not None:
            known["module"] = self.module.to_dict()

        encoded = _merge(self.extra, known)
        # Re-run the wire validator so manually constructed or mutated nested
        # values cannot bypass encode-time validation.
        type(self).from_dict(encoded)
        return encoded


@dataclass(frozen=True)
class DeploymentSignatureResponse:
    """One deployment's persisted artifact metadata response.

    ``status=unavailable`` describes a deployment that exists but has no
    readable metadata. An available response may still carry an interface whose
    own status is unknown. Those states are separate from a known interface with
    empty input and output lists.
    """

    status: DeploymentSignatureStatus
    deployment_id: str
    litellm_model: str | None = None
    metadata: DeploymentArtifactMetadata | None = None
    reason: DeploymentSignatureUnavailableReason | None = None
    extra: dict[str, JSONValue] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> DeploymentSignatureResponse:
        obj = _object(value, "response")
        status = _enum(
            _required(obj, "status", "response"),
            frozenset(("available", "unavailable")),
            "response.status",
        )
        deployment_id = _string(
            _required(obj, "deployment_id", "response"),
            "response.deployment_id",
            nonempty=True,
        )
        raw_model = _required(obj, "litellm_model", "response")
        if raw_model is None:
            litellm_model = None
        else:
            litellm_model = _string(raw_model, "response.litellm_model", nonempty=True)

        if status == "available":
            if "reason" in obj:
                raise DeploymentMetadataError("response.reason is forbidden when metadata is available")
            return cls(
                status="available",
                deployment_id=deployment_id,
                litellm_model=litellm_model,
                metadata=DeploymentArtifactMetadata.from_dict(_required(obj, "metadata", "response")),
                extra=_extras(
                    obj,
                    frozenset(("status", "deployment_id", "litellm_model", "metadata", "reason")),
                    "response",
                ),
            )

        if "metadata" in obj:
            raise DeploymentMetadataError("response.metadata is forbidden when metadata is unavailable")
        reason = _enum(
            _required(obj, "reason", "response"),
            _SIGNATURE_UNAVAILABLE_REASONS,
            "response.reason",
        )
        return cls(
            status="unavailable",
            deployment_id=deployment_id,
            litellm_model=litellm_model,
            reason=cast(DeploymentSignatureUnavailableReason, reason),
            extra=_extras(
                obj,
                frozenset(("status", "deployment_id", "litellm_model", "metadata", "reason")),
                "response",
            ),
        )

    def to_dict(self) -> dict[str, JSONValue]:
        known: dict[str, JSONValue] = {
            "status": self.status,
            "deployment_id": self.deployment_id,
            "litellm_model": self.litellm_model,
        }
        if self.status == "available":
            known["metadata"] = None if self.metadata is None else self.metadata.to_dict()
            if self.reason is not None:
                known["reason"] = self.reason
        else:
            known["reason"] = self.reason
            if self.metadata is not None:
                known["metadata"] = self.metadata.to_dict()
        encoded = _merge(self.extra, known)
        type(self).from_dict(encoded)
        return encoded


def decode_deployment_artifact_metadata(value: Mapping[str, Any]) -> DeploymentArtifactMetadata:
    """Decode and validate one deployment artifact metadata object."""

    return DeploymentArtifactMetadata.from_dict(value)
