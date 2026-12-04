"""高层接口的路径、参数与返回值。"""

from __future__ import annotations

import pytest

from citric_msr import MsrClient, MsrConfig, MsrNotFoundError
from tests.helpers import FIXTURES, FakeResponse, load_fixture

BASE = "https://monster-siren.hypergryph.com"


async def test_get_albums(client_factory):
    payload = load_fixture("albums.json")
    client, session = client_factory(FakeResponse(body=payload))

    albums = await client.get_albums()

    assert albums == payload["data"]
    assert session.calls == [(f"{BASE}/api/albums", None)]


async def test_get_album_info_accepts_numeric_cid(client_factory):
    payload = load_fixture("album_info.json")
    client, session = client_factory(FakeResponse(body=payload))

    info = await client.get_album_info(226)

    assert info == payload["data"]
    assert session.calls[0][0] == f"{BASE}/api/album/226/data"


async def test_get_album_detail(client_factory):
    payload = load_fixture("album_detail.json")
    client, session = client_factory(FakeResponse(body=payload))

    detail = await client.get_album_detail("0226")

    assert detail == payload["data"]
    assert session.calls[0][0] == f"{BASE}/api/album/0226/detail"


async def test_get_songs(client_factory):
    payload = load_fixture("songs.json")
    client, session = client_factory(FakeResponse(body=payload))

    songs = await client.get_songs()

    assert songs == payload["data"]
    assert session.calls == [(f"{BASE}/api/songs", None)]


async def test_get_song(client_factory):
    payload = load_fixture("song.json")
    client, session = client_factory(FakeResponse(body=payload))
    cid = payload["data"]["cid"]

    song = await client.get_song(cid)

    assert song == payload["data"]
    assert session.calls[0][0] == f"{BASE}/api/song/{cid}"


async def test_get_song_url_refetches_song(client_factory):
    payload = load_fixture("song.json")
    client, session = client_factory(FakeResponse(body=payload))
    cid = payload["data"]["cid"]

    url = await client.get_song_url(cid)

    assert url == payload["data"]["sourceUrl"]
    assert session.calls[0][0] == f"{BASE}/api/song/{cid}"


async def test_get_lyrics_returns_raw_lrc(client_factory):
    payload = load_fixture("song_with_lyric.json")
    lyric = (FIXTURES / "lyric.lrc").read_bytes().decode("utf-8")
    data = payload["data"]
    client, session = client_factory(
        FakeResponse(body=payload),
        FakeResponse(text=lyric),
    )

    text = await client.get_lyrics(data["cid"])

    assert text == lyric
    assert session.calls[1] == (data["lyricUrl"], None)


async def test_get_lyrics_without_lyric_raises(client_factory):
    payload = load_fixture("song.json")
    client, session = client_factory(FakeResponse(body=payload))

    with pytest.raises(MsrNotFoundError) as excinfo:
        await client.get_lyrics(payload["data"]["cid"])

    assert excinfo.value.type == "not_found"
    assert len(session.calls) == 1


async def test_get_news_first_page(client_factory):
    payload = load_fixture("news_page_1.json")
    client, session = client_factory(FakeResponse(body=payload))

    page = await client.get_news()

    assert page == payload["data"]
    assert session.calls == [(f"{BASE}/api/news", None)]


async def test_get_news_with_cursor(client_factory):
    payload = load_fixture("news_page_1.json")
    client, session = client_factory(FakeResponse(body=payload))

    await client.get_news(last_cid="027729")

    assert session.calls[0][1] == {"lastCid": "027729"}


async def test_get_news_accepts_int_cursor(client_factory):
    payload = load_fixture("news_page_1.json")
    client, session = client_factory(FakeResponse(body=payload))

    await client.get_news(last_cid=123)

    assert session.calls[0][1] == {"lastCid": "123"}


async def test_iter_news_follows_cursor(client_factory):
    pages = [
        load_fixture("news_page_1.json"),
        load_fixture("news_page_2.json"),
        load_fixture("news_page_last.json"),
    ]
    client, session = client_factory(*(FakeResponse(body=page) for page in pages))

    items = [item async for item in client.iter_news()]

    expected = sum(len(page["data"]["list"]) for page in pages)
    assert len(items) == expected
    assert [call[1] for call in session.calls] == [
        None,
        {"lastCid": pages[0]["data"]["list"][-1]["cid"]},
        {"lastCid": pages[1]["data"]["list"][-1]["cid"]},
    ]


async def test_get_news_detail(client_factory):
    payload = load_fixture("news_detail.json")
    client, session = client_factory(FakeResponse(body=payload))
    cid = payload["data"]["cid"]

    detail = await client.get_news_detail(cid)

    assert detail == payload["data"]
    assert session.calls[0][0] == f"{BASE}/api/news/{cid}"


async def test_get_recommends(client_factory):
    payload = load_fixture("recommends.json")
    client, session = client_factory(FakeResponse(body=payload))

    recommends = await client.get_recommends()

    assert recommends == payload["data"]
    assert session.calls == [(f"{BASE}/api/recommends", None)]


async def test_get_fontset(client_factory):
    payload = load_fixture("fontset.json")
    client, session = client_factory(FakeResponse(body=payload))

    fonts = await client.get_fontset()

    assert fonts == payload["data"]
    assert session.calls == [(f"{BASE}/api/fontset", None)]


async def test_search_strips_keyword(client_factory):
    payload = load_fixture("search.json")
    client, session = client_factory(FakeResponse(body=payload))

    result = await client.search("  孤星  ")

    assert result == payload["data"]
    assert session.calls[0] == (f"{BASE}/api/search", {"keyword": "孤星"})


async def test_search_albums_with_cursor(client_factory):
    payload = load_fixture("search_albums_page_1.json")
    client, session = client_factory(FakeResponse(body=payload))

    page = await client.search_albums("塞壬", last_cid="2450")

    assert page == payload["data"]
    assert session.calls[0][1] == {"keyword": "塞壬", "lastCid": "2450"}


async def test_search_news(client_factory):
    payload = load_fixture("search_news_page_1.json")
    client, session = client_factory(FakeResponse(body=payload))

    page = await client.search_news("e")

    assert page == payload["data"]
    assert session.calls[0][1] == {"keyword": "e"}


async def test_iter_search_albums_follows_cursor(client_factory):
    pages = [
        load_fixture("search_albums_page_1.json"),
        load_fixture("search_albums_page_2.json"),
        load_fixture("search_albums_page_last.json"),
    ]
    client, session = client_factory(*(FakeResponse(body=page) for page in pages))

    items = [item async for item in client.iter_search_albums("塞壬")]

    assert len(items) == sum(len(page["data"]["list"]) for page in pages)
    assert len(session.calls) == 3
    assert session.calls[0][1] == {"keyword": "塞壬"}
    assert session.calls[1][1] == {"keyword": "塞壬", "lastCid": pages[0]["data"]["list"][-1]["cid"]}


async def test_iter_search_news_follows_cursor(client_factory):
    pages = [
        load_fixture("search_news_page_1.json"),
        load_fixture("search_news_page_2.json"),
        load_fixture("search_news_page_last.json"),
    ]
    client, session = client_factory(*(FakeResponse(body=page) for page in pages))

    items = [item async for item in client.iter_search_news("e")]

    assert len(items) == sum(len(page["data"]["list"]) for page in pages)
    assert len(session.calls) == 3
    assert session.calls[1][1] == {"keyword": "e", "lastCid": pages[0]["data"]["list"][-1]["cid"]}


async def test_request_supports_absolute_url(client_factory):
    payload = {"code": 0, "msg": "", "data": {"ok": True}}
    client, session = client_factory(FakeResponse(body=payload))

    result = await client.request("https://example.com/api/x")

    assert result == {"ok": True}
    assert session.calls[0] == ("https://example.com/api/x", None)


async def test_request_adds_leading_slash(client_factory):
    client, session = client_factory(FakeResponse(body={"code": 0, "msg": "", "data": []}))

    await client.request("api/albums")

    assert session.calls[0][0] == f"{BASE}/api/albums"


async def test_context_manager_closes_session(client_factory):
    client, session = client_factory()

    async with client as entered:
        assert entered is client

    assert session.closed is True


async def test_real_session_is_lazy_and_reusable():
    client = MsrClient(MsrConfig(impersonate="", timeout=5.0))

    assert client._session is None
    session = client._ensure_session()
    assert client._ensure_session() is session
    assert client.config.base_url == BASE

    await client.close()
    assert client._session is None
    await client.close()
