"""专辑相关响应。"""

from __future__ import annotations

from typing import TypedDict

__all__ = ["AlbumBrief", "AlbumDetail", "AlbumInfo", "AlbumSearchItem", "AlbumSong"]


class AlbumBrief(TypedDict):
    """``/api/albums`` 列表条目。"""

    cid: str
    name: str
    coverUrl: str
    artistes: list[str]


class AlbumInfo(TypedDict):
    """``/api/album/{cid}/data``：元数据与 ``artistes``，没有歌曲列表。"""

    cid: str
    name: str
    intro: str
    belong: str
    coverUrl: str
    coverDeUrl: str
    artistes: list[str]


class AlbumSong(TypedDict):
    """专辑详情里的歌曲条目，没有 ``albumCid``。"""

    cid: str
    name: str
    artistes: list[str]


class AlbumDetail(TypedDict):
    """``/api/album/{cid}/detail``：元数据与 ``songs``，没有 ``artistes``。"""

    cid: str
    name: str
    intro: str
    belong: str
    coverUrl: str
    coverDeUrl: str
    songs: list[AlbumSong]


class AlbumSearchItem(TypedDict):
    """搜索专辑的结果条目，比 ``AlbumBrief`` 多一个 ``belong``。"""

    cid: str
    name: str
    belong: str
    coverUrl: str
    artistes: list[str]
