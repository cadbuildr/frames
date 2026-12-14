"""``part`` / ``assembly`` for the sub-library ``tslot``: each item gets the
id ``frames.<sub>:<ClassName>`` (``frames.tslot:TSlotBox``).

Foundation derives an item id from the ``cadbuildr.libraries`` entry point
that covers its module. Those entry points exist in an installed wheel, but
not in a test tree or a web-archive load, where every module here would
fall back to ``frames`` and mix the T-slot items into the frames ids. An
explicit id is the same everywhere. ``cadbuildr.frames``' own items keep the
plain ``frames:<ClassName>`` ids.
"""

from __future__ import annotations

from typing import Any

from cadbuildr.foundation.library import assembly as _assembly
from cadbuildr.foundation.library import part as _part


def _scoped(decorator: Any) -> Any:
    def wrapper(_cls: Any = None, **kwargs: Any) -> Any:
        def apply(cls: Any) -> Any:
            sub = cls.__module__.split(".")[2]  # cadbuildr.frames.<sub>...
            kwargs.setdefault("id", f"frames.{sub}:{cls.__name__}")
            return decorator(**kwargs)(cls)

        return apply(_cls) if _cls is not None else apply

    return wrapper


part = _scoped(_part)
assembly = _scoped(_assembly)
