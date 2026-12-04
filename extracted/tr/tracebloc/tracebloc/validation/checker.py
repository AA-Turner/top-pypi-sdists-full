import os
import shutil
from collections.abc import Iterable
from inspect import getmembers, isclass
from typing import TYPE_CHECKING, Any, cast

from tracebloc.compat.frameworks import missing_extra_hint
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_loading import load_model
from tracebloc.utils.staging import MAX_STAGING_NAME_LENGTH, model_staging_dir
from tracebloc.validation.header_rules import missing_framework_message
from tracebloc.validation.rewriter import ModelFileRewriter

# The forwarding properties below give the checker the rewriter's state, so the
# type checker reads it as one; at run time the base is a plain object.
_RewriterState = ModelFileRewriter if TYPE_CHECKING else object


# base class for checks on model file
class ModelChecker(_RewriterState):
    """Generic model-file checks: rewrite, load, sanity-check.

    The parse/rewrite half (metadata extraction, ``MyModel`` renaming,
    wrapper codegen) lives in the composed headless
    :class:`~tracebloc.validation.rewriter.ModelFileRewriter` (#288
    Step 3); this class adds what the interactive SDK upload flow needs
    on top — the tqdm progress bar, ``load_model`` execution of the
    rewritten file, and the ``model_func_checks`` verdict tuple.

    The rewriter's state fields (``framework``, ``category``,
    ``tmp_file`` …) are exposed on this class as forwarding properties
    (installed right below the class body), so every existing consumer
    — ``User.__set_model_val_params`` reads them, tests set them — keeps
    working against a single copy of the state owned by the rewriter.
    """

    MAX_MODEL_NAME_LENGTH = MAX_STAGING_NAME_LENGTH
    model: Any = None
    notallowed = ["__MACOSX", "__pycache__"]

    def __init__(
        self,
        progress_bar: Any,
        model_name: str | None = None,
        model_path: str | None = None,
        expected_category: str | None = None,
    ) -> None:  # pragma: no cover
        self._rewriter = ModelFileRewriter()
        self._rewriter.expected_category = expected_category
        self.model_name = model_name
        self.model_path = model_path
        self.progress_bar = progress_bar

    # ------------------------------------------------------------------
    # Rewrite surface — delegated to the composed ModelFileRewriter.
    # ------------------------------------------------------------------

    def prepare_file(self, temp_file: str) -> None:
        return self._rewriter.prepare_file(temp_file)

    def get_variables(self, temp_file: str) -> tuple[bool, list[int], list[str]]:
        return self._rewriter.get_variables(temp_file)

    def edit_file(
        self, temp_file: str, filelines: list[str], remove_lines: Iterable[int] | None = None
    ) -> None:
        return self._rewriter.edit_file(temp_file, filelines, remove_lines)

    # ------------------------------------------------------------------
    # Load + sanity-check half — needs tqdm/load_model, stays here.
    # ------------------------------------------------------------------

    def check_my_model(self) -> None:
        """
        Check if model is MyModel is present in model file
        """
        try:
            # getmembers walks every attribute of the model. Some estimators
            # expose properties that raise on an *unfitted* instance —
            # lifelines CoxPHFitter raises AttributeError ("Must call `fit`
            # first."), scikit-survival RandomSurvivalForest raises
            # NotImplementedError on feature_importances_. The result is
            # unused (this only asserts the object is inspectable, and
            # load_model already validated it), so a property that isn't
            # readable before fitting must not fail the check.
            try:
                getmembers(self.model, isclass)
            except (AttributeError, NotImplementedError):
                pass
            self.progress_bar.update(1)
        except Exception as e:  # pragma: no cover
            self.message = f"Please upload file as per docs ({format_exception(e)})"
            raise

    def extract_multiple_file(self) -> bool:
        import zipfile

        # A checker that loads a file is always given its path.
        with open(cast(str, self.model_path), "rb") as file:
            with zipfile.ZipFile(file, "r") as zip_ref:
                zip_ref.extractall(self.tmp_file_path)
        return False

    def load_model_file(self) -> None:
        # A checker that loads a file is always given its path and name.
        model_path = cast(str, self.model_path)
        # ``os.path``, not ``rsplit("/")``: a Windows path has no "/" (#898).
        file = os.path.split(model_path)[1]
        self.tmp_file_path = model_staging_dir(model_path, cast(str, self.model_name))
        if not os.path.isdir(self.tmp_file_path):
            os.mkdir(self.tmp_file_path)
        # check if file contains the MyModel function
        try:
            if os.path.splitext(str(file))[1] == ".zip":
                self.extract_multiple_file()
            else:
                self.tmp_file = os.path.join(self.tmp_file_path, str(file))
                self.file_name = str(file)
                shutil.copy2(model_path, self.tmp_file_path)
            sources: list[str] = []
            for tmp_f in os.listdir(self.tmp_file_path):
                full_path = os.path.join(self.tmp_file_path, tmp_f)
                # Only Python source carries the framework/category/model
                # metadata this step parses (``prepare_file`` reads the file as
                # UTF-8 text). Skip directories, ignored entries, and any
                # non-.py artifact. ``tmpmodel_<name>`` is shared with the
                # link / custom-loss step, which may leave a binary
                # ``trained_weights.pkl`` (or a ``loss.py`` / ``tokenizer.json``)
                # there — opening a binary as text raised a cryptic
                # "'utf-8' codec can't decode byte 0x80" on a same-session
                # re-upload. (``isdir`` must use the full path, not the bare
                # entry name, to actually detect subdirectories.)
                if os.path.isdir(full_path) or tmp_f in self.notallowed:
                    continue
                if not tmp_f.endswith(".py"):
                    continue
                sources.append(full_path)
                self.prepare_file(full_path)
            if self.framework == "" or self.framework is None:
                raise Exception(missing_framework_message(sources))
            self.model = load_model(
                filename=self.file_name,
                tmp_model_file_path=self.tmp_file,
                tmp_dir_path=self.tmp_file_path,
                message=self.message,
            )
            self.check_my_model()
        except Exception as e:  # pragma: no cover
            if os.path.exists(self.tmp_file_path):
                shutil.rmtree(self.tmp_file_path)
            if self.message == "":
                self.message = f"\nError loading the model file as {format_exception(e)}"
            raise

    def model_func_checks(self) -> tuple[bool, str, str | None, Any]:
        try:
            self.load_model_file()
            self.message = "all checks passed"
            eligible = not self.file_not_allowed
        except Exception as e:  # noqa: BLE001 - loads and runs the user's model file; its error is the answer
            self.message = f"\n\nModel checks failed with error:\n {format_exception(e)}{missing_extra_hint(e)}"
            eligible = False

        if not eligible:
            if self.file_not_allowed:
                self.message = f"\n\nWe don't support torch hub models, please provide torchvision models"
            return eligible, self.message, None, self.progress_bar

        return True, self.message, self.model_name, self.progress_bar


def _delegated_state(name: str) -> property:
    """Forwarding property: ``ModelChecker.<name>`` ⇄ its composed
    ``ModelFileRewriter`` instance, so the rewrite state has exactly one
    owner (#288 Step 3) while every existing reader/writer of these
    attributes on the checker keeps working unchanged."""

    # The checker's own composed rewriter, read from outside its class body.
    def read(self: ModelChecker) -> Any:
        return getattr(self._rewriter, name)  # pyright: ignore[reportPrivateUsage]

    def write(self: ModelChecker, value: Any) -> None:
        setattr(self._rewriter, name, value)  # pyright: ignore[reportPrivateUsage]

    return property(read, write, doc=f"Delegates to ModelFileRewriter.{name}.")


for _field in ModelFileRewriter.STATE_FIELDS:
    setattr(ModelChecker, _field, _delegated_state(_field))
del _field  # pyright: ignore[reportPossiblyUnboundVariable] - STATE_FIELDS is never empty


# --- Deprecated aliases (see _deprecation.py) ---
from tracebloc.compat.deprecation import deprecated_aliases

__getattr__, __dir__ = deprecated_aliases(
    {
        "CheckModel": "ModelChecker",
    }
)
