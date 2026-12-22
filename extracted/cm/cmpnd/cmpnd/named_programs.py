"""Programs declared by name: ``cmpnd.Program`` and the ``@cmpnd.program`` decorator.

A ``cmpnd.Program`` is a DSPy module with two more things: the name of the program it
is, and the LM it runs on. It holds the module that does the work as a submodule, so
it nests inside a larger DSPy program like any other module. The name is the
program's handle: traces from a ``cmpnd.Client`` run of it go to the program with that
name in the caller's organization, which the platform creates on first use.

``@cmpnd.program(name)`` is a shorter way to define one. Above a ``dspy.Module`` class,
it returns a ``cmpnd.Program`` subclass of the same name, so that

    @cmpnd.program("capital-qa")
    class CapitalQA(dspy.Module): ...

    qa = CapitalQA(lm=lm)

builds the same program as ``cmpnd.Program("capital-qa", module=<the class as
written>(), lm=lm)``.

When programs nest, the outermost program's LM wins, so a caller can always choose the
model from outside. Each program records the LM it applied in a DSPy settings key, and
a program inside applies its own LM only when the key is unset.

A program adds no span to a trace. Calling one calls its module directly, past the
``dspy.Module.__call__`` that traces a module, so a program, a program that wraps
another, and a program nested in a larger module all trace as the module they hold.

This module imports dspy, so ``cmpnd`` loads it only when a caller first uses
``cmpnd.Program`` or ``cmpnd.program``.
"""

from __future__ import annotations

import contextlib
import inspect
import weakref
from collections.abc import Callable, Sequence
from typing import Any

import dspy
from dspy.clients import base_lm  # pyright: ignore[reportMissingTypeStubs]  # dspy re-exports BaseLM untyped

from .preview import Route
from .program_naming import validate_program_name

# The DSPy settings key that holds the LM the outermost running program applied.
PROGRAM_LM_SETTING = "cmpnd_program_lm"

# The source of each class @cmpnd.program decorated, read when it was decorated. The
# class's qualified name changes then (see `program`), and before Python 3.13
# `inspect.getsource` finds a class by that name.
_DECLARED_SOURCE: weakref.WeakKeyDictionary[type, str] = weakref.WeakKeyDictionary()


def _check_lm(lm: Any, usage: str) -> None:
    if not isinstance(lm, base_lm.BaseLM):
        raise TypeError(f"A program needs an LM such as dspy.LM(...), not {type(lm).__name__}: {usage}")


def _check_module(module: object) -> None:
    if not isinstance(module, dspy.Module):
        raise TypeError(f"A Program needs a DSPy module, not {type(module).__name__}")


def _without_self(signature: inspect.Signature) -> inspect.Signature:
    return signature.replace(
        parameters=list(signature.parameters.values())[1:], return_annotation=inspect.Signature.empty
    )


_ModuleMeta: Any = type(dspy.Module)  # DSPy's metaclass, which every dspy.Module uses


class _ProgramMeta(_ModuleMeta):
    """DSPy's metaclass, with each program class's constructor arguments for help().

    DSPy's metaclass defines ``__call__``, which hides a class's ``__init__`` from
    ``inspect.signature``. A property here is read by ``inspect`` and not listed by
    ``help()``.
    """

    @property
    def __signature__(cls) -> inspect.Signature:
        return _without_self(inspect.signature(cls.__init__))


class Program(dspy.Module, metaclass=_ProgramMeta):
    """A DSPy module with a program name and the LM it runs on.

    A program holds the DSPy module that does the work. Run it through a
    ``cmpnd.Client``, and its traces go to the program with its name in your
    organization:

        >>> qa = cmpnd.Program("capital-qa", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/gpt-5-mini"))
        >>> with cmpnd.Client() as client:
        ...     client.run_program(qa, question="What is the capital of France?")

    ``@cmpnd.program(name)`` is a shorter way to define a program on a class you
    write. Use this constructor when one class serves several programs, when you
    cannot edit the class, or when its constructor already takes ``lm``.

    Attributes:
        name: The program's name: 1 to 64 letters, digits, ".", "_" or "-", starting
            with a letter or digit and not with "p_". Programs in one organization
            that share a name share a history.
        module: The DSPy module that does the work. It is a submodule of the program,
            so ``named_predictors()`` and optimizers find its predictors, also when
            the program is inside a larger DSPy module.
        lm: The LM the program runs on. When programs nest, the outermost program's
            LM wins, so a caller can choose the model from outside.
        routes: Private routes the deployed program serves, built with
            ``cmpnd.preview.Route``. A preview API; see ``cmpnd.preview``.
        tools: MCP tools that route functions call directly. Deploy pins these
            alongside the tools on the module.

    Declaring a program makes no network call. The platform creates the program
    the first time a client sends one of its traces. Calling a program directly
    runs it on its LM and records nothing under its name.
    """

    def __init__(
        self,
        name: str,
        *,
        module: dspy.Module,
        routes: Sequence[Route] = (),
        tools: Sequence[dspy.Tool] = (),
        lm: dspy.BaseLM,  # pyright: ignore[reportAttributeAccessIssue]  # dspy re-exports BaseLM untyped
    ) -> None:
        """Declare a program named ``name`` that runs ``module`` on ``lm``."""
        super().__init__()
        self.name = validate_program_name(name)
        _check_module(module)
        _check_lm(lm, "cmpnd.Program(name, module=..., lm=dspy.LM(...))")
        self.module: Any = module
        self.routes = tuple(routes)
        self.tools = tuple(tools)
        self.lm = lm

    def _lm_context(self) -> Any:
        """A context that applies this program's LM, unless an enclosing program applied one.

        Every way of running a program enters this context, so it is also where a
        program refuses sketch mode.
        """
        _refuse_sketch_mode(self)
        if dspy.settings.get(PROGRAM_LM_SETTING) is not None:
            return contextlib.nullcontext()
        return dspy.context(lm=self.lm, **{PROGRAM_LM_SETTING: self.lm})

    def __call__(self, *args: Any, **inputs: Any) -> dspy.Prediction:
        """Run the module on this program's LM, and return its prediction.

        The program makes no span of its own. ``dspy.Module.__call__`` makes a span for
        each module it runs, and this method calls the module directly instead, so
        wrapped and nested programs add no layers to a trace. A subclass that overrides
        ``forward`` goes through ``dspy.Module.__call__`` and traces as itself.
        """
        with self._lm_context():
            if runs_itself(self):
                return super().__call__(*args, **inputs)
            return self.module(*args, **inputs)

    async def acall(self, *args: Any, **inputs: Any) -> dspy.Prediction:
        """Run the module asynchronously, with no span for the program itself, as ``__call__`` does."""
        with self._lm_context():
            if runs_itself(self):
                return await getattr(super(), "acall")(*args, **inputs)  # dspy's Module.acall is untyped
            return await self.module.acall(*args, **inputs)

    def forward(self, *args: Any, **inputs: Any) -> dspy.Prediction:
        """Run the module on this program's LM. A subclass may override this to add behavior."""
        with self._lm_context():
            return self.module(*args, **inputs)

    async def aforward(self, *args: Any, **inputs: Any) -> dspy.Prediction:
        """Run the module asynchronously on this program's LM, as ``forward`` does."""
        with self._lm_context():
            return await self.module.acall(*args, **inputs)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r}, lm={getattr(self.lm, 'model', self.lm)!r})"


def _refuse_sketch_mode(program: Program) -> None:
    """Refuse to run a named program where ``auto_instrument()`` records the call.

    ``auto_instrument()`` is sketch mode: it traces every DSPy call and has no program
    names, so a named program it ran would trace with no name. A ``cmpnd.Client``
    replaces the global callback with its own for the calls it runs, so a program run
    through a client, at any depth, is not refused. With no instrumentation, a program
    runs as plain DSPy and traces nothing.
    """
    from . import callback

    callbacks = dspy.settings.get("callbacks") or []
    if any(isinstance(cb, callback.CmpndCallback) and cb.traces_globally for cb in callbacks):
        raise TypeError(
            f"{program.name!r} is a named cmpnd.Program, and auto_instrument() traces without program "
            "names. Run it through a cmpnd.Client: client.run_program(program, ...) to call it, or "
            "client.evaluate(program, devset, metric) to evaluate it."
        )


def _with_lm(signature: inspect.Signature) -> inspect.Signature:
    """``signature`` with a required keyword ``lm`` added before any ``**kwargs``."""
    parameters = list(signature.parameters.values())
    at = next((i for i, p in enumerate(parameters) if p.kind is inspect.Parameter.VAR_KEYWORD), len(parameters))
    parameters.insert(at, inspect.Parameter("lm", inspect.Parameter.KEYWORD_ONLY, annotation="dspy.BaseLM"))
    return signature.replace(parameters=parameters)


def runs_itself(program: Program) -> bool:
    """Whether running ``program`` means running its own code, not only its module.

    A subclass that overrides ``forward`` or ``aforward`` adds behavior around its
    module, so calling it runs that code as a traced module, and a client optimizes the
    program itself. Any other program only runs its module, so its trace's root and
    structure match the module run plain.
    """
    cls = type(program)
    return cls.forward is not Program.forward or cls.aforward is not Program.aforward


def program(name: str, *, routes: Sequence[Route] = ()) -> Callable[[type[dspy.Module]], type[Program]]:
    """Declare a program on a DSPy module class, where the class is defined.

    ``@cmpnd.program(name)`` is a shorter way to write the ``cmpnd.Program``
    constructor. Above a ``dspy.Module`` class, it returns a ``cmpnd.Program``
    subclass of the same name. That subclass takes the class's own constructor
    arguments and a required keyword ``lm``, and builds the class as written as the
    program's ``module``:

        >>> @cmpnd.program("capital-qa")
        ... class CapitalQA(dspy.Module):
        ...     def __init__(self):
        ...         super().__init__()
        ...         self.answer = dspy.Predict("question -> answer")
        ...
        ...     def forward(self, question):
        ...         return self.answer(question=question)
        >>> qa = CapitalQA(lm=dspy.LM("openai/gpt-5-mini"))
        >>> with cmpnd.Client() as client:
        ...     client.run_program(qa, question="What is the capital of France?")

    ``qa`` is the same program as ``cmpnd.Program("capital-qa", module=<CapitalQA as
    written>(), lm=...)``, and the class's attributes are on ``qa.module``.

    A decorated class has one name. Use the ``cmpnd.Program`` constructor when one
    class serves several programs, when you cannot edit the class, or when its
    constructor already takes ``lm``. ``help(cmpnd.Program)`` gives the name rules
    and how a program runs.
    """
    validate_program_name(name)
    routes = tuple(routes)

    def decorate(module_class: Any) -> Any:
        if not (isinstance(module_class, type) and issubclass(module_class, dspy.Module)):
            raise TypeError("@cmpnd.program() decorates a dspy.Module class")
        if issubclass(module_class, Program):
            raise TypeError(f"{module_class.__name__} is already a program; subclass it instead of decorating it")
        if "lm" in inspect.signature(module_class.__init__).parameters:
            raise TypeError(
                f"{module_class.__name__}.__init__ already takes lm, so it cannot be decorated. "
                "Wrap an instance instead: cmpnd.Program(name, module=..., lm=...)"
            )
        try:
            _DECLARED_SOURCE[module_class] = inspect.getsource(module_class)
        except (OSError, TypeError):
            pass  # no source to read, as in a bare REPL; a deploy then fails as it would undecorated

        def __init__(self: Any, *args: Any, lm: Any = None, **kwargs: Any) -> None:
            # lm has a default only so that a missing LM gets the message below.
            _check_lm(lm, f"{module_class.__name__}(..., lm=dspy.LM(...))")
            Program.__init__(self, name, module=module_class(*args, **kwargs), lm=lm, routes=routes)

        qualname = module_class.__qualname__
        signature = _with_lm(inspect.signature(module_class.__init__))
        __init__.__qualname__ = f"{qualname}.__init__"
        __init__.__module__ = module_class.__module__
        __init__.__doc__ = f"Build a {module_class.__name__} as the module of a program named {name!r}."
        setattr(__init__, "__signature__", signature)
        doc = f"A cmpnd.Program named {name!r}, which runs {module_class.__name__} as written."
        if module_class.__doc__:
            doc += "\n\n" + inspect.cleandoc(module_class.__doc__)
        decorated = _ProgramMeta(
            module_class.__name__,
            (Program,),
            {
                "__init__": __init__,
                "__module__": module_class.__module__,
                "__qualname__": qualname,
                "__doc__": doc,
                "_cmpnd_module": module_class,
            },
        )
        # The decorated class takes the class's name in its module, so pickle would find
        # it, not the class as written, when it looks a module instance's class up by
        # name. The class as written moves under the decorated one, where pickle finds it.
        # The attribute's single leading underscore keeps it out of help().
        module_class.__qualname__ = f"{qualname}._cmpnd_module"
        return decorated

    return decorate


def declared_source(cls: type) -> str | None:
    """The source of a class ``@cmpnd.program`` decorated, read before it was renamed."""
    return _DECLARED_SOURCE.get(cls)
