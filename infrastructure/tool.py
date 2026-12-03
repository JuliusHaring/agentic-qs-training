from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

from pydantic_ai import Tool


def _never_fail(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as error:  # noqa: BLE001 — SafeTool must never raise
            print(f"\033[31mTool {func.__name__} failed with error: {error}\033[0m")
            return {"ok": False, "error": str(error), **kwargs}

    return wrapper


class SafeTool(Tool):
    def __init__(self, func: Callable[..., Any], **kwargs: Any) -> None:
        super().__init__(_never_fail(func), **kwargs)
