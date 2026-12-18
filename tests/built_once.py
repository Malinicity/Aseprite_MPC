"""Build a starting sprite once per session and hand every test its own copy.

A launch of Aseprite costs about 0.13 s, and a helper that draws the same eight frames for
forty tests makes hundreds of them. `@built_once` runs the helper the first time it is
called with some arguments, keeps the saved file, and from then on copies it to the name
the test asked for. The workers of a parallel run share the kept files.

Use it only on a helper that does nothing but build one sprite from its arguments.
"""

from __future__ import annotations

import contextlib
import functools
import hashlib
import inspect
import os
import shutil
from collections.abc import Callable
from pathlib import Path

from aseprite_mcp.tools.common import resolve_path

_kept: Path | None = None


def keep_in(folder: Path) -> None:
    """Where this session keeps the built files (set by the workspace fixture)."""
    global _kept
    folder.mkdir(parents=True, exist_ok=True)
    _kept = folder


def built_once(name: Callable[..., str] | None = None) -> Callable:
    """Decorate a helper whose first parameter is the sprite name, or the pytest `request`
    together with `name(request, suffix)`, which says what file the helper writes."""
    def decorate(fn: Callable) -> Callable:
        signature = inspect.signature(fn)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            values = dict(bound.arguments)
            target = values.pop(next(iter(signature.parameters)))
            suffix = values.pop("suffix", "")
            filename = target if name is None else name(target, suffix)
            key = f"{fn.__module__}.{fn.__qualname__}{sorted(values.items())!r}"
            assert _kept is not None, "the workspace fixture has not run"
            kept = _kept / f"{hashlib.sha256(key.encode()).hexdigest()[:24]}.aseprite"
            path = Path(resolve_path(filename))
            if kept.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with contextlib.suppress(PermissionError):      # Windows, while it is replaced
                    shutil.copyfile(kept, path)
                    return filename
            fn(*args, **kwargs)
            partial = kept.with_suffix(f".{os.getpid()}")
            shutil.copyfile(path, partial)
            try:
                os.replace(partial, kept)
            except PermissionError:      # Windows: another worker is reading the same file
                partial.unlink(missing_ok=True)
            return filename
        return wrapper
    return decorate
