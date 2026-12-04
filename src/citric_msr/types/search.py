"""聚合搜索结果。"""

from __future__ import annotations

from typing import TypedDict

from .album import AlbumSearchItem
from .common import Page
from .news import NewsSummary

__all__ = ["SearchData"]


class SearchData(TypedDict):
    """``/api/search`` 的 ``data``：两类结果各取第一页。"""

    albums: Page[AlbumSearchItem]
    news: Page[NewsSummary]
