"""跨接口共享的响应结构。"""

from __future__ import annotations

from typing import TypedDict

__all__ = ["Cover", "FontSet", "JsonValue", "Page"]

type JsonValue = dict[str, JsonValue] | list[JsonValue] | str | int | float | bool | None
"""接口 ``data`` 可能出现的 JSON 值。"""


class Page[T](TypedDict):
    """游标分页的一页。

    ``end`` 为 ``True`` 表示没有下一页；否则拿 ``list[-1]["cid"]`` 当 ``lastCid``
    继续请求。这个结构同时用于新闻与两类搜索。
    """

    list: list[T]
    end: bool


class Cover(TypedDict):
    """推荐位封面在 CDN 上的相对描述。"""

    private: bool
    path: str


class FontSet(TypedDict):
    """一组字体在 CDN 上的各个格式。"""

    tt: str
    eot: str
    svg: str
    woff: str
