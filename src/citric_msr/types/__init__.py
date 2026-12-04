"""接口响应类型。

全部用 :class:`typing.TypedDict` 标注，运行时仍是普通 ``dict``：接口新增字段会原样
保留，不做运行时校验。字段名的两套拼写（``artistes`` / ``artists``）按接口原样保留。
"""

from __future__ import annotations

from .album import AlbumBrief, AlbumDetail, AlbumInfo, AlbumSearchItem, AlbumSong
from .common import Cover, FontSet, JsonValue, Page
from .news import NewsDetail, NewsSummary, Recommend
from .search import SearchData
from .song import SongBrief, SongDetail, SongsData

__all__ = [
    "AlbumBrief",
    "AlbumDetail",
    "AlbumInfo",
    "AlbumSearchItem",
    "AlbumSong",
    "Cover",
    "FontSet",
    "JsonValue",
    "NewsDetail",
    "NewsSummary",
    "Page",
    "Recommend",
    "SearchData",
    "SongBrief",
    "SongDetail",
    "SongsData",
]
