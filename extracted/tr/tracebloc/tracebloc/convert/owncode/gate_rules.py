"""What the platform's upload check lets model code import and reach.

A copy of the check's own tables, held equal to them by
``tests/convert_owncode/test_gate_rules_contract.py``, which reads the check's
source at a pinned commit. Generated model code is held to these before
anything uploads, so a refusal names the peer's file and line here rather than
arriving from the platform after the upload.
"""

#: Top-level imports the check admits, in every task.
ALLOWED_IMPORTS = frozenset(
    {
        "__future__",
        "abc",
        "catboost",
        "collections",
        "copy",
        "dataclasses",
        "einops",
        "enum",
        "functools",
        "interpret",
        "itertools",
        "lifelines",
        "lightgbm",
        "math",
        "numbers",
        "numpy",
        "operator",
        "peft",
        "pycox",
        "pytorch_forecasting",
        "sklearn",
        "sksurv",
        "timm",
        "torch",
        "torchvision",
        "transformers",
        "typing",
        "warnings",
        "xgboost",
    }
)

#: Calls the check refuses by their full dotted name.
BANNED_CALLS = frozenset(
    {
        "__import__",
        "compile",
        "eval",
        "exec",
        "importlib.__import__",
        "importlib.import_module",
        "marshal.load",
        "marshal.loads",
        "open",
        "os.popen",
        "os.system",
        "pickle.load",
        "pickle.loads",
        "subprocess.Popen",
        "subprocess.call",
        "subprocess.check_call",
        "subprocess.check_output",
        "subprocess.run",
    }
)

#: Dotted prefixes of refused calls.
BANNED_CALL_PREFIXES = ("os.exec", "os.spawn")

#: Names that reach any module or the interpreter without spelling one.
MODULE_REACH_NAMES = frozenset(
    {
        "__builtins__",
        "__globals__",
        "__import__",
        "__loader__",
        "__spec__",
        "__subclasses__",
        "_ctypes",
        "_posixsubprocess",
        "builtins",
        "ctypes",
        "f_builtins",
        "f_globals",
        "f_locals",
        "posix",
        "sys",
    }
)

#: Builtins that hand back a namespace dict, refused as a bare name in any position.
NAMESPACE_BUILTINS = frozenset({"globals", "locals", "vars"})

#: The dunder reach names, refused as a string literal too: a namespace dict is
#: keyed by them (``torch.__dict__["__builtins__"]``).
BANNED_NAMESPACE_KEYS = frozenset(
    name for name in MODULE_REACH_NAMES if name.startswith("__") and name.endswith("__")
)

#: The process environment, under every name a library re-exports it as.
ENVIRONMENT_NAMES = frozenset(
    {
        "environ",
        "environb",
        "getenv",
        "getenvb",
        "putenv",
        "unsetenv",
    }
)

#: Library members that hand an upload what the gate keeps from it, refused by
#: name on any receiver: ``numpy.lib.stride_tricks`` views memory past an
#: array's end, and sklearn's ``get_equivalent_estimator`` builds a LightGBM
#: estimator from a string.
LIBRARY_ESCAPE_NAMES = frozenset(
    {
        "_hist_gradient_boosting",
        "_stride_tricks_impl",
        "get_equivalent_estimator",
        "stride_tricks",
    }
)

#: Members of the admitted standard-library modules that evaluate strings as
#: code or fetch by a string name, refused on any receiver.
STDLIB_ESCAPE_NAMES = frozenset(
    {
        "ForwardRef",
        "_create_fn",
        "_eval_type",
        "_evaluate",
        "attrgetter",
        "bltns",
        "get_type_hints",
        "inspect",
        "make_dataclass",
        "methodcaller",
        "singledispatch",
        "singledispatchmethod",
    }
)

#: torch modules that compile, load or unpack native code.
NATIVE_CODE_MODULES = ("torch.package", "torch.utils.cpp_extension")

#: Loaders that put a shared object into the process.
NATIVE_CODE_LOADERS = frozenset(
    {
        "torch.classes.load_library",
        "torch.ops.load_library",
    }
)

#: Builtins refused when the attribute name is not a string literal.
DYNAMIC_ATTRIBUTE_CALLS = frozenset(
    {
        "getattr",
        "setattr",
    }
)

#: The admitted modules whose members are listed: only these members may be
#: reached, by import, attribute or ``getattr``.
MEMBER_ALLOWED: dict[str, frozenset[str]] = {
    "typing": frozenset(
        {
            "Annotated",
            "Any",
            "AnyStr",
            "Callable",
            "ClassVar",
            "Collection",
            "Container",
            "Coroutine",
            "Counter",
            "DefaultDict",
            "Deque",
            "Dict",
            "Final",
            "FrozenSet",
            "Generator",
            "Generic",
            "Hashable",
            "Iterable",
            "Iterator",
            "List",
            "Literal",
            "Mapping",
            "MutableMapping",
            "MutableSequence",
            "MutableSet",
            "NamedTuple",
            "NewType",
            "NoReturn",
            "Optional",
            "OrderedDict",
            "Protocol",
            "Reversible",
            "Sequence",
            "Set",
            "Sized",
            "SupportsAbs",
            "SupportsBytes",
            "SupportsComplex",
            "SupportsFloat",
            "SupportsIndex",
            "SupportsInt",
            "SupportsRound",
            "TYPE_CHECKING",
            "Text",
            "Tuple",
            "Type",
            "TypeVar",
            "TypedDict",
            "Union",
            "cast",
            "final",
            "get_args",
            "get_origin",
            "overload",
            "runtime_checkable",
        }
    ),
    "functools": frozenset(
        {
            "WRAPPER_ASSIGNMENTS",
            "WRAPPER_UPDATES",
            "cache",
            "cached_property",
            "cmp_to_key",
            "lru_cache",
            "partial",
            "partialmethod",
            "reduce",
            "total_ordering",
            "update_wrapper",
            "wraps",
        }
    ),
    "copy": frozenset(
        {
            "Error",
            "copy",
            "deepcopy",
        }
    ),
    "dataclasses": frozenset(
        {
            "Field",
            "FrozenInstanceError",
            "InitVar",
            "KW_ONLY",
            "MISSING",
            "asdict",
            "astuple",
            "dataclass",
            "field",
            "fields",
            "is_dataclass",
            "replace",
        }
    ),
    "enum": frozenset(
        {
            "Enum",
            "EnumMeta",
            "EnumType",
            "Flag",
            "IntEnum",
            "IntFlag",
            "StrEnum",
            "auto",
            "unique",
        }
    ),
    "abc": frozenset(
        {
            "ABC",
            "ABCMeta",
            "abstractclassmethod",
            "abstractmethod",
            "abstractproperty",
            "abstractstaticmethod",
            "update_abstractmethods",
        }
    ),
    "itertools": frozenset(
        {
            "accumulate",
            "chain",
            "combinations",
            "combinations_with_replacement",
            "compress",
            "count",
            "cycle",
            "dropwhile",
            "filterfalse",
            "groupby",
            "islice",
            "pairwise",
            "permutations",
            "product",
            "repeat",
            "starmap",
            "takewhile",
            "tee",
            "zip_longest",
        }
    ),
    "warnings": frozenset(
        {
            "catch_warnings",
            "filterwarnings",
            "resetwarnings",
            "simplefilter",
            "warn",
            "warn_explicit",
        }
    ),
    "__future__": frozenset(
        {
            "absolute_import",
            "annotations",
            "division",
            "generator_stop",
            "generators",
            "nested_scopes",
            "print_function",
            "unicode_literals",
            "with_statement",
        }
    ),
    "operator": frozenset(
        {
            "abs",
            "add",
            "and_",
            "concat",
            "contains",
            "countOf",
            "eq",
            "floordiv",
            "ge",
            "getitem",
            "gt",
            "iadd",
            "iand",
            "iconcat",
            "ifloordiv",
            "ilshift",
            "imatmul",
            "imod",
            "imul",
            "index",
            "indexOf",
            "inv",
            "invert",
            "ior",
            "ipow",
            "irshift",
            "is_",
            "is_not",
            "isub",
            "itemgetter",
            "itruediv",
            "ixor",
            "le",
            "length_hint",
            "lshift",
            "lt",
            "matmul",
            "mod",
            "mul",
            "ne",
            "neg",
            "not_",
            "or_",
            "pos",
            "pow",
            "rshift",
            "sub",
            "truediv",
            "truth",
            "xor",
        }
    ),
    "numbers": frozenset(
        {
            "Complex",
            "Integral",
            "Number",
            "Rational",
            "Real",
        }
    ),
    "einops": frozenset(
        {
            "EinopsError",
            "asnumpy",
            "einsum",
            "pack",
            "parse_shape",
            "rearrange",
            "reduce",
            "repeat",
            "unpack",
        }
    ),
}

#: Full dotted paths admitted beyond a listed member.
EXTRA_MEMBER_PATHS = frozenset(
    {
        "einops.layers",
        "einops.layers.torch",
        "einops.layers.torch.Rearrange",
        "einops.layers.torch.Reduce",
        "itertools.chain.from_iterable",
    }
)

#: Modules that share a restricted module's name but are their own.
DISTINCT_NAMESAKES = frozenset(
    {
        "collections.abc",
        "numpy.typing",
    }
)
