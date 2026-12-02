"""Headless model-file rewriter (#288 Step 3).

``ModelFileRewriter`` is the parse/rewrite core that used to live inside
``ModelChecker``: it extracts the declared metadata constants from a
model file (``get_variables``) and renames the user's entry point to the
canonical ``MyModel`` (``edit_file``, through ``rename_entry_points``).

Headless means: no progress bar (tqdm) and no model loading. The class
is constructible with zero arguments and operates purely on source
text/files, so the backend's ``check_model_utils`` fork can delegate its
rewrite path to this class (report §5 WS-C step 4, backend-side ticket)
without dragging in the SDK's interactive upload UX. To keep that
import path lean, this module imports only the stdlib,
``tracebloc.utils.constants`` and ``header_rules`` (stdlib and constants
too) at module scope; LibCST is imported when a file is renamed.

``ModelChecker`` (``tracebloc/validation/checker.py``) composes an
instance of this class and forwards its rewrite state, keeping the
checker's surface unchanged.
"""

import os
from collections.abc import Iterable
from typing import Any

from tracebloc.utils.constants import (
    PYTORCH_FRAMEWORK,
    TORCH_HUB_PATTERN,
    SKLEARN_FRAMEWORK,
    Framework,
    TaskCategory,
)
from tracebloc.validation.header_rules import (
    RETIRED_FRAMEWORK,
    SHAPE_VALUES,
    check_choice,
    header_values,
    required_values,
    whole_number,
)

#: The name the loader calls: ``load_model`` runs ``loaded_model.MyModel()``.
ENTRY_POINT = "MyModel"

# Metadata fields that declare a HuggingFace / external-hub reference. #1495
# blocks these — a model must build its architecture locally.
_HF_HUB_FIELDS = ("model_id", "tokenizer_id", "hf_token")


def rename_entry_points(source: str, names: Iterable[str | None]) -> str:
    """``source`` with each module-level class or function named in ``names``,
    and every reference to it, renamed to ``MyModel``.

    The rename is by token (LibCST scope analysis), so strings, comments,
    attribute names and same-named bindings in other scopes stay as written,
    and the rest of the file is reproduced byte for byte. A file LibCST cannot
    parse comes back unchanged, for the loader to report Python's own error.
    """
    import libcst
    from libcst.metadata import Assignment, MetadataWrapper, ScopeProvider

    try:
        wrapper = MetadataWrapper(libcst.parse_module(source))
    except libcst.ParserSyntaxError:
        return source
    module_scope = wrapper.resolve(ScopeProvider)[wrapper.module]
    if module_scope is None:
        return source
    targets: set[libcst.CSTNode] = set()
    for name in {str(name) for name in names if name} - {ENTRY_POINT}:
        for assignment in module_scope.assignments[name]:
            if isinstance(assignment, Assignment) and isinstance(
                assignment.node, (libcst.ClassDef, libcst.FunctionDef)
            ):
                targets.add(assignment.node.name)
                targets.update(
                    access.node
                    for access in assignment.references
                    if isinstance(access.node, libcst.Name)
                )
    if not targets:
        return source

    class _Rename(libcst.CSTTransformer):
        def leave_Name(self, original_node: libcst.Name, updated_node: libcst.Name) -> libcst.Name:  # noqa: N802 (LibCST hook)
            if original_node in targets:
                return updated_node.with_changes(value=ENTRY_POINT)
            return updated_node

    return wrapper.module.visit(_Rename()).code


class ModelFileRewriter:
    """Parse a model file's metadata and rewrite it around ``MyModel``.

    State model: one instance accumulates the metadata extracted by
    ``get_variables`` (framework, category, entry-point names, shapes,
    …) as instance attributes, which ``prepare_file`` then consults to
    choose and drive the rewrite. ``STATE_FIELDS`` enumerates that
    shared state; ``ModelChecker`` forwards exactly these attributes to
    its composed rewriter instance.
    """

    # Every attribute get_variables/prepare_file read or write — the
    # contract ModelChecker's forwarding properties are generated from.
    STATE_FIELDS = (
        "message",
        "file_name",
        "tmp_file",
        "tmp_file_path",
        "file_not_allowed",
        "main_method",
        "main_class",
        "output_classes",
        "image_size",
        "batch_size",
        "max_batch_size",
        "framework",
        "model_type",
        "model_id",
        "category",
        "num_feature_points",
        "sequence_length",
        "forecast_horizon",
        "hf_token",
        "tokenizer_id",
        "vocab_size",
    )

    message: str = ""
    tmp_file_path: str = ""
    file_name: str = "model.py"
    tmp_file: str = ""
    main_method: Any = ""
    main_class: Any = ""
    output_classes: Any = ""
    image_size: Any = None
    batch_size: Any = None
    #: Optional: the largest batch memory sizing may raise ``batch_size`` to.
    max_batch_size: Any = None
    framework: Any = None
    model_type: Any = ""
    model_id: Any = None
    category: Any = None
    num_feature_points: Any = None
    sequence_length: Any = None
    forecast_horizon: Any = None
    hf_token: Any = None
    tokenizer_id: Any = None
    vocab_size: Any = None

    def __init__(self) -> None:
        self.file_not_allowed = False

    def prepare_file(self, temp_file: str) -> None:
        try:
            main_file, remove_lines, filelines = self.get_variables(temp_file)
            if self.framework == PYTORCH_FRAMEWORK and main_file:
                self.tmp_file = os.path.join(self.tmp_file_path, self.file_name)
                self.edit_file(temp_file, filelines, remove_lines)
            elif self.framework == SKLEARN_FRAMEWORK and main_file:
                self.tmp_file = os.path.join(self.tmp_file_path, self.file_name)
                self.edit_file(temp_file, filelines, remove_lines)
            elif main_file and self.framework.lower() == RETIRED_FRAMEWORK:
                # TF upload support was removed in 1.0.0.
                # Reject here with a clear message — otherwise a TensorFlow model
                # file falls through this chain and dies later in load_model with
                # a raw missing-`tensorflow` ImportError instead of the retirement
                # note. (`Framework.TENSORFLOW` is gone, so match the literal the
                # file still declares.)
                raise Exception(
                    "TensorFlow model upload support was removed in tracebloc "
                    "1.0.0. Re-implement your model in PyTorch "
                    "and set framework='pytorch'. Existing TensorFlow experiments "
                    "remain readable."
                )
            elif main_file and self.framework == "":
                raise Exception("\nFramework argument missing in file")
        except Exception as e:
            raise e

    def get_variables(self, temp_file: str) -> tuple[bool, list[int], list[str]]:
        main_file = False
        remove_lines: list[int] = []
        with open(temp_file, "r", encoding="utf-8-sig") as tmp_fp:
            filedata = tmp_fp.read()
            if TORCH_HUB_PATTERN in filedata:
                self.file_not_allowed = True

        # Hub fields declared IN THIS FILE (not shared self.* state), so a hub
        # reference in an auxiliary file of a multi-file upload is caught too.
        declared_hf_fields: list[str] = []
        for attribute, value in header_values(filedata.split("\n")):
            # Canonicalise model_type; engine/backend want it stripped-lower.
            if attribute == "model_type" and isinstance(value, str):
                value = value.strip().lower()

            setattr(self, attribute, value)

            if (
                attribute in _HF_HUB_FIELDS
                and value is not None
                and attribute not in declared_hf_fields
            ):
                declared_hf_fields.append(attribute)

            if attribute == "framework" and not main_file:
                self.file_name = os.path.split(temp_file)[1]
                main_file = True

        # HuggingFace / hub-referenced models are no longer accepted (#1495).
        # Checked per-file (each file's own declarations, tracked above) so a
        # hub reference in an auxiliary file of a multi-file upload is caught too
        # — not only the main file that declares `framework`.
        if declared_hf_fields:
            raise Exception(
                "HuggingFace / hub-referenced models are no longer supported "
                f"(declared: {', '.join(declared_hf_fields)}). Build the model "
                "architecture locally and upload your model and its weights "
                "through the tracebloc path instead of referencing a hub id."
            )

        if main_file:
            # A shape value the category does not read is dropped.
            for name, used_by in SHAPE_VALUES.items():
                if self.category not in used_by:
                    setattr(self, name, None)

            if self.framework is None:
                raise Exception("Framework parameter missing from file")
            if str(self.framework).lower() != RETIRED_FRAMEWORK:
                check_choice("framework", self.framework, Framework)
            if self.category is None:
                raise Exception("Category parameter missing from file")
            check_choice("category", self.category, TaskCategory)
            lines = filedata.split("\n")
            for name in required_values(self.framework, self.category):
                setattr(self, name, whole_number(name, getattr(self, name), lines))
            # Optional: absent or ``None`` means no cap; a declared value must
            # be a whole number of at least 1.
            if self.max_batch_size is not None:
                self.max_batch_size = whole_number(
                    "max_batch_size", self.max_batch_size, lines, minimum=1
                )
            # sequence_length is held to the model's own limit once the model
            # is built: tracebloc.utils.sequence_length, via TorchNLPModelerBase.

        return main_file, remove_lines, filedata.split("\n")

    def edit_file(
        self, temp_file: str, filelines: list[str], remove_lines: Iterable[int] | None = None
    ) -> None:
        """Write ``filelines``, less the ``remove_lines`` indexes, to
        ``temp_file``; a PyTorch or sklearn file gets its ``main_class`` and
        ``main_method`` renamed to ``MyModel`` (``rename_entry_points``)."""
        removed = set(remove_lines or ())
        source = "\n".join(
            fileline
            for linenum, fileline in enumerate(filelines)
            if linenum not in removed
        )
        try:
            if self.framework in (PYTORCH_FRAMEWORK, SKLEARN_FRAMEWORK):
                source = rename_entry_points(
                    source, (self.main_class, self.main_method)
                )
            with open(temp_file, "w", encoding="utf-8") as tmp_fp:
                tmp_fp.write(source)
        except Exception as e:
            # Deferred: the headless module scope stays os and constants (the docstring).
            import logging
            from tracebloc.console.logger import say

            say(e, level=logging.ERROR)
            raise
