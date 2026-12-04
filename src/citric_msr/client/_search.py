"""搜索接口。"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import cast

from ..types import AlbumSearchItem, NewsSummary, Page, SearchData
from ._core import _ClientCore
from ._helpers import _cid, _iter_pages, _keyword

__all__ = ["_SearchApi"]


class _SearchApi(_ClientCore):
    """``/api/search`` 与两个单类搜索接口。"""

    async def search(self, keyword: str) -> SearchData:
        """聚合搜索：专辑与新闻各返回第一页。"""

        data = await self.request("/api/search", params={"keyword": _keyword(keyword)})
        return cast("SearchData", data)

    async def search_albums(
        self,
        keyword: str,
        *,
        last_cid: str | int | None = None,
    ) -> Page[AlbumSearchItem]:
        """只搜专辑；用 ``last_cid`` 翻页。"""

        cursor = _cid(last_cid, name="last_cid") if last_cid is not None else None
        data = await self.request(
            "/api/search/album",
            params={"keyword": _keyword(keyword), "lastCid": cursor},
        )
        return cast("Page[AlbumSearchItem]", data)

    async def search_news(
        self,
        keyword: str,
        *,
        last_cid: str | int | None = None,
    ) -> Page[NewsSummary]:
        """只搜新闻；用 ``last_cid`` 翻页。"""

        cursor = _cid(last_cid, name="last_cid") if last_cid is not None else None
        data = await self.request(
            "/api/search/news",
            params={"keyword": _keyword(keyword), "lastCid": cursor},
        )
        return cast("Page[NewsSummary]", data)

    async def iter_search_albums(self, keyword: str) -> AsyncIterator[AlbumSearchItem]:
        """自动翻页的专辑搜索。"""

        async def fetch(cursor: str | None) -> Page[AlbumSearchItem]:
            return await self.search_albums(keyword, last_cid=cursor)

        async for item in _iter_pages(fetch, cursor_of=lambda item: item["cid"]):
            yield item

    async def iter_search_news(self, keyword: str) -> AsyncIterator[NewsSummary]:
        """自动翻页的新闻搜索。"""

        async def fetch(cursor: str | None) -> Page[NewsSummary]:
            return await self.search_news(keyword, last_cid=cursor)

        async for item in _iter_pages(fetch, cursor_of=lambda item: item["cid"]):
            yield item
