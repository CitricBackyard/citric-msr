"""歌曲相关响应。"""

from __future__ import annotations

from typing import TypedDict

__all__ = ["SongBrief", "SongDetail", "SongsData"]


class SongBrief(TypedDict):
    """``/api/songs`` 列表条目。注意字段名是 ``artists``。"""

    cid: str
    name: str
    albumCid: str
    artists: list[str]


class SongDetail(TypedDict):
    """``/api/song/{cid}``。

    ``sourceUrl`` 是带过期时间的 CDN 签名地址，播放或下载前应重新取一次；
    ``lyricUrl`` / ``mvUrl`` / ``mvCoverUrl`` 都可能是 ``None``。
    """

    cid: str
    name: str
    albumCid: str
    sourceUrl: str
    lyricUrl: str | None
    mvUrl: str | None
    mvCoverUrl: str | None
    artists: list[str]


class SongsData(TypedDict):
    """``/api/songs`` 的 ``data``：全部歌曲与首页自动播放的 cid。"""

    list: list[SongBrief]
    autoplay: str
