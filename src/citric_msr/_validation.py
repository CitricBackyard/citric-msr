"""配置与方法的参数校验。"""

from __future__ import annotations

__all__ = ["require_int", "require_number", "require_str"]


def require_int(value: object, *, name: str, minimum: int) -> int:
    """要求 ``value`` 是整数且 ``>= minimum``，返回它。"""

    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    return value


def require_number(value: object, *, name: str, minimum: float, exclusive: bool = False) -> None:
    """要求 ``value`` 是数字且满足下界；``exclusive`` 时严格大于。"""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    if exclusive:
        if value <= minimum:
            raise ValueError(f"{name} must be > {minimum}, got {value}")
    elif value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def require_str(value: object, *, name: str, allow_empty: bool = False) -> str:
    """要求 ``value`` 是字符串；默认不允许空串。"""

    if not isinstance(value, str):
        raise TypeError(f"{name} must be a str, got {type(value).__name__}")
    if not allow_empty and not value:
        raise ValueError(f"{name} must not be empty")
    return value
