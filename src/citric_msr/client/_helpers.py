"""客户端内部共用的小工具。"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable

from ..types.common import Page

#: 路径参数里不允许出现的字符，避免把 cid 拼成别的路由。
_FORBIDDEN_PATH_CHARS = frozenset("/?#")


def _backoff(base: float, attempt: int) -> float:
    """第 ``attempt`` 次（从 0 开始）重试前的等待时间：``base`` 起，每次翻倍。"""

    return base * (2**attempt)


def _cid(value: str | int, *, name: str = "cid") -> str:
    """把 cid 统一成字符串，并挡掉会破坏 URL 的字符。"""

    if isinstance(value, bool):
        raise TypeError(f"{name} must be a str or int, got bool")
    text = str(value).strip()
    if not text:
        raise ValueError(f"{name} must not be empty")
    if any(char in _FORBIDDEN_PATH_CHARS for char in text):
        raise ValueError(f"{name} must not contain '/', '?' or '#', got {value!r}")
    return text


def _keyword(value: str) -> str:
    """搜索关键字：去掉首尾空白并拒绝空串，和网页端提交前的 trim 一致。"""

    if not isinstance(value, str):
        raise TypeError(f"keyword must be a str, got {type(value).__name__}")
    text = value.strip()
    if not text:
        raise ValueError("keyword must not be empty")
    return text


async def _iter_pages[T](
    fetch: Callable[[str | None], Awaitable[Page[T]]],
    *,
    cursor_of: Callable[[T], str],
) -> AsyncIterator[T]:
    """按 ``lastCid`` 游标逐页产出。

    ``fetch(None)`` 取第一页；``end=True`` 或空页时停止。游标不前进也停止，
    避免服务端异常时死循环。
    """

    cursor: str | None = None
    while True:
        page = await fetch(cursor)
        items = page["list"]
        for item in items:
            yield item
        if page["end"] or not items:
            return
        next_cursor = cursor_of(items[-1])
        if next_cursor == cursor:  # pragma: no cover - 服务端异常时防止死循环
            return
        cursor = next_cursor
