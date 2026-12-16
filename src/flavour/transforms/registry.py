"""Tiny name → function registry for melody transforms."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

Transform = Callable[..., dict[str, Any]]

_REGISTRY: dict[str, Transform] = {}


def register(name: str) -> Callable[[Transform], Transform]:
    def decorator(fn: Transform) -> Transform:
        _REGISTRY[name] = fn
        return fn

    return decorator


def get(name: str) -> Transform:
    if name not in _REGISTRY:
        known = ", ".join(sorted(_REGISTRY)) or "(none)"
        raise KeyError(f"Unknown transform {name!r}. Available: {known}.")
    return _REGISTRY[name]


def available() -> list[str]:
    return sorted(_REGISTRY)


def unregister(name: str) -> None:
    _REGISTRY.pop(name, None)
