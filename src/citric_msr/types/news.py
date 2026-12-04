"""新闻与首页推荐响应。"""

from __future__ import annotations

from typing import TypedDict

from .common import Cover

__all__ = ["NewsDetail", "NewsSummary", "Recommend"]


class NewsSummary(TypedDict):
    """新闻列表与搜索结果条目。"""

    cid: str
    title: str
    cate: int
    date: str


class NewsDetail(TypedDict):
    """``/api/news/{cid}``；``content`` 是原始 HTML 片段。"""

    cid: str
    title: str
    cate: int
    author: str
    content: str
    date: str


class Recommend(TypedDict):
    """``/api/recommends`` 列表条目。

    ``type`` 取 ``1`` 时 ``data`` 是专辑 cid，``2`` 时是新闻 cid，``3`` 时是外部 URL。
    """

    title: str
    coverUrl: str
    cover: Cover
    description: str
    type: int
    data: str
