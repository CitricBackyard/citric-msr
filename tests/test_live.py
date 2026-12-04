"""需要真实网络的测试；默认跳过，设 ``CITRIC_MSR_LIVE=1`` 才跑。"""

from __future__ import annotations

import os

import pytest

from citric_msr import MsrClient

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.environ.get("CITRIC_MSR_LIVE") != "1",
        reason="set CITRIC_MSR_LIVE=1 to run live tests",
    ),
]


async def test_live_catalog():
    async with MsrClient() as client:
        albums = await client.get_albums()
        assert albums and albums[0]["cid"]

        songs = await client.get_songs()
        assert songs["list"] and songs["autoplay"]


async def test_live_album_and_song():
    async with MsrClient() as client:
        albums = await client.get_albums()
        cid = albums[0]["cid"]

        info = await client.get_album_info(cid)
        detail = await client.get_album_detail(cid)
        assert info["cid"] == detail["cid"] == cid
        assert len(detail["songs"]) > 0

        song = await client.get_song(detail["songs"][0]["cid"])
        assert song["sourceUrl"].startswith("https://")
        assert song["albumCid"] == cid


async def test_live_news_and_search():
    async with MsrClient() as client:
        page = await client.get_news()
        assert 0 < len(page["list"]) <= 10

        news = await client.get_news_detail(page["list"][0]["cid"])
        assert news["title"]

        result = await client.search("孤星")
        assert "albums" in result and "news" in result
        assert result["albums"]["list"]


async def test_live_lyrics():
    async with MsrClient() as client:
        songs = await client.get_songs()
        for brief in songs["list"][:20]:
            song = await client.get_song(brief["cid"])
            if song["lyricUrl"]:
                text = await client.get_lyrics(brief["cid"])
                assert "[0" in text
                return
        pytest.skip("no lyric found in the first 20 songs")
