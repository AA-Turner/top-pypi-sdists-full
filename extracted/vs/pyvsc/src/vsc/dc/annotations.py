"""Access to the annotations a class itself declares, on every supported Python.

Up to Python 3.13 they are a dict in the class's ``__dict__``. Python 3.14
evaluates annotations on demand (PEP 649/749), so ``__dict__`` has none."""
import sys

if sys.version_info >= (3, 14):
    import annotationlib

    def own_annotations(cls):
        """Return a new dict of the annotations declared on ``cls`` itself. A name
        that is not defined yet is given as a ``ForwardRef``."""
        return dict(annotationlib.get_annotations(
            cls, format=annotationlib.Format.FORWARDREF))
else:
    def own_annotations(cls):
        """Return a new dict of the annotations declared on ``cls`` itself."""
        return dict(cls.__dict__.get("__annotations__", {}))


def remove_annotations(cls, names):
    """Remove ``names`` from the annotations declared on ``cls``."""
    names = set(names)
    if names:
        cls.__annotations__ = {
            k: v for k, v in own_annotations(cls).items() if k not in names}
