"""新闻、推荐位与字体接口。"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import cast

from ..types import FontSet, NewsDetail, NewsSummary, Page, Recommend
from ._core import _ClientCore
from ._helpers import _cid, _iter_pages

__all__ = ["_NewsApi"]


class _NewsApi(_ClientCore):
    """``/api/news*``、``/api/recommends``、``/api/fontset``。"""

    async def get_news(self, *, last_cid: str | int | None = None) -> Page[NewsSummary]:
        """新闻列表的一页。

        :param last_cid: 上一页最后一条的 cid；不传就是第一页。
        """

        cursor = _cid(last_cid, name="last_cid") if last_cid is not None else None
        data = await self.request("/api/news", params={"lastCid": cursor})
        return cast("Page[NewsSummary]", data)

    async def iter_news(self) -> AsyncIterator[NewsSummary]:
        """自动翻页，按服务端顺序逐条产出新闻。"""

        async def fetch(cursor: str | None) -> Page[NewsSummary]:
            return await self.get_news(last_cid=cursor)

        async for item in _iter_pages(fetch, cursor_of=lambda item: item["cid"]):
            yield item

    async def get_news_detail(self, cid: str | int) -> NewsDetail:
        """新闻详情；``content`` 是原始 HTML。"""

        news_cid = _cid(cid)
        data = await self.request(f"/api/news/{news_cid}")
        return cast("NewsDetail", data)

    async def get_recommends(self) -> list[Recommend]:
        """首页推荐位。"""

        data = await self.request("/api/recommends")
        return cast("list[Recommend]", data)

    async def get_fontset(self) -> dict[str, FontSet]:
        """站点字体表，键是字体族名。"""

        data = await self.request("/api/fontset")
        return cast("dict[str, FontSet]", data)
