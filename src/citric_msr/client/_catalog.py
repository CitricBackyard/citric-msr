"""专辑与歌曲接口。"""

from __future__ import annotations

from typing import cast

from ..errors import MsrNotFoundError
from ..types import AlbumBrief, AlbumDetail, AlbumInfo, SongDetail, SongsData
from ._core import _ClientCore
from ._helpers import _cid

__all__ = ["_CatalogApi"]


class _CatalogApi(_ClientCore):
    """``/api/albums``、``/api/album/*``、``/api/songs``、``/api/song/*``。"""

    async def get_albums(self) -> list[AlbumBrief]:
        """全部专辑，服务端一次返回，没有分页。"""

        data = await self.request("/api/albums")
        return cast("list[AlbumBrief]", data)

    async def get_album_info(self, cid: str | int) -> AlbumInfo:
        """专辑元数据与 ``artistes``，不含歌曲列表。"""

        album_cid = _cid(cid)
        data = await self.request(f"/api/album/{album_cid}/data")
        return cast("AlbumInfo", data)

    async def get_album_detail(self, cid: str | int) -> AlbumDetail:
        """专辑元数据与 ``songs``，不含 ``artistes``。"""

        album_cid = _cid(cid)
        data = await self.request(f"/api/album/{album_cid}/detail")
        return cast("AlbumDetail", data)

    async def get_songs(self) -> SongsData:
        """全部歌曲与首页自动播放的 cid。"""

        data = await self.request("/api/songs")
        return cast("SongsData", data)

    async def get_song(self, cid: str | int) -> SongDetail:
        """单曲详情，含音频、歌词与 MV 地址。

        ``sourceUrl`` 是带过期时间的签名地址，播放或下载前应重新调用一次。
        """

        song_cid = _cid(cid)
        data = await self.request(f"/api/song/{song_cid}")
        return cast("SongDetail", data)

    async def get_song_url(self, cid: str | int) -> str:
        """当前可用的音频直链；内部会重新取一次单曲详情。"""

        song = await self.get_song(cid)
        return song["sourceUrl"]

    async def get_lyrics(self, cid: str | int) -> str:
        """原样返回 LRC 文本，不解析、不截断。

        歌曲没有歌词时抛 :class:`~citric_msr.errors.MsrNotFoundError`。
        """

        song = await self.get_song(cid)
        url = song["lyricUrl"]
        if not url:
            raise MsrNotFoundError(
                f"/api/song/{_cid(cid)}",
                "this song has no lyrics",
            )
        return await self._fetch_text(url)
