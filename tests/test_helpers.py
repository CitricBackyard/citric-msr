"""内部小工具、游标翻页与 URL 构造。"""

from __future__ import annotations

from importlib.metadata import version

import pytest

from citric_msr import MsrClient, MsrConfig
from citric_msr.client._helpers import _backoff, _cid, _iter_pages, _keyword


def test_version_matches_metadata():
    import citric_msr

    assert citric_msr.__version__ == version("citric-msr")


def test_cid_accepts_str_and_int():
    assert _cid("0226") == "0226"
    assert _cid(" 0226 ") == "0226"
    assert _cid(226) == "226"


@pytest.mark.parametrize("value", ["", "   ", True, "a/b", "a?b", "a#b"])
def test_cid_rejects_invalid_values(value):
    with pytest.raises((TypeError, ValueError)):
        _cid(value)


def test_keyword_is_trimmed():
    assert _keyword("  孤星  ") == "孤星"


@pytest.mark.parametrize("value", ["", "   ", 1, None])
def test_keyword_rejects_invalid_values(value):
    with pytest.raises((TypeError, ValueError)):
        _keyword(value)


async def test_iter_pages_follows_cursor_and_stops_on_end():
    pages = [
        {"list": [{"cid": "1"}, {"cid": "2"}], "end": False},
        {"list": [{"cid": "3"}], "end": True},
    ]
    calls: list[str | None] = []

    async def fetch(cursor: str | None):
        calls.append(cursor)
        return pages.pop(0)

    items = [item async for item in _iter_pages(fetch, cursor_of=lambda item: item["cid"])]

    assert items == [{"cid": "1"}, {"cid": "2"}, {"cid": "3"}]
    assert calls == [None, "2"]


async def test_iter_pages_stops_on_empty_page():
    async def fetch(cursor: str | None):
        return {"list": [], "end": False}

    items = [item async for item in _iter_pages(fetch, cursor_of=lambda item: item["cid"])]

    assert items == []


def test_backoff_doubles():
    assert _backoff(1.0, 0) == 1.0
    assert _backoff(1.0, 1) == 2.0
    assert _backoff(0.5, 2) == 2.0


def test_client_url_construction():
    client = MsrClient(MsrConfig(base_url="https://example.com/"))

    assert client._url("/api/albums") == "https://example.com/api/albums"
    assert client._url("api/albums") == "https://example.com/api/albums"
    assert client._url("https://other.example/x") == "https://other.example/x"
    assert repr(client) == "MsrClient(base_url='https://example.com')"
