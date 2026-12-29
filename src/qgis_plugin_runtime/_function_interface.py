from __future__ import annotations

from collections.abc import Callable


class implements[F: Callable[..., object]]:  # noqa: N801
    """Decorator that makes the type checker verify that a function matches the given signature F."""

    def __new__(cls, fn: F, /) -> F:
        return fn
