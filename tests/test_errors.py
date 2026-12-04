"""错误映射、重试与消息整理。"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import pytest
from curl_cffi.requests.exceptions import RequestException

from citric_msr import MsrConfig, MsrError, MsrNotFoundError, MsrResponseError, MsrTransportError
from citric_msr.client._core import _format_message
from tests.helpers import FakeResponse, load_fixture


async def test_not_found_code_104(client_factory):
    payload = load_fixture("not_found.json")
    client, session = client_factory(FakeResponse(body=payload))

    with pytest.raises(MsrNotFoundError) as excinfo:
        await client.get_song("doesnotexist")

    error = excinfo.value
    assert error.code == 104
    assert error.type == "not_found"
    assert isinstance(error, LookupError)
    assert error.retryable is False
    assert "can‘t find target" in error.message
    assert len(session.calls) == 1


async def test_validation_error_is_http_400(client_factory):
    payload = load_fixture("validation_error.json")
    client, session = client_factory(FakeResponse(400, payload))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.request("/api/search")

    error = excinfo.value
    assert error.status == 400
    assert error.retryable is False
    assert "keyword: required (missing_field)" in error.message
    assert len(session.calls) == 1


async def test_albums_page_param_is_http_400(client_factory):
    payload = load_fixture("albums_page_error.json")
    client, _ = client_factory(FakeResponse(400, payload))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.request("/api/albums", params={"page": 2})

    assert excinfo.value.status == 400
    assert "page: should be an integer (invalid)" in excinfo.value.message


async def test_server_error_retries_then_raises(client_factory):
    payload = load_fixture("server_error.json")
    client, session = client_factory(
        FakeResponse(500, payload),
        FakeResponse(500, payload),
        FakeResponse(500, payload),
    )

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    error = excinfo.value
    assert error.status == 500
    assert error.retryable is True
    assert "服务器发生错误" in error.message
    assert len(session.calls) == 3


async def test_server_error_recovers_on_retry(client_factory):
    payload = load_fixture("albums.json")
    client, session = client_factory(
        FakeResponse(500, load_fixture("server_error.json")),
        FakeResponse(body=payload),
    )

    albums = await client.get_albums()

    assert albums == payload["data"]
    assert len(session.calls) == 2


async def test_transport_error_retries_then_raises(client_factory):
    failure = RequestException("connection reset")
    client, session = client_factory(failure, failure, failure)

    with pytest.raises(MsrTransportError) as excinfo:
        await client.get_albums()

    error = excinfo.value
    assert error.type == "transport"
    assert error.retryable is True
    assert "connection reset" in error.message
    assert len(session.calls) == 3


async def test_transport_error_recovers_on_retry(client_factory):
    payload = load_fixture("albums.json")
    client, session = client_factory(
        RequestException("connection reset"),
        FakeResponse(body=payload),
    )

    albums = await client.get_albums()

    assert albums == payload["data"]
    assert len(session.calls) == 2


async def test_retries_can_be_disabled(client_factory):
    payload = load_fixture("server_error.json")
    client, session = client_factory(
        FakeResponse(500, payload),
        config=MsrConfig(transport_retries=0),
    )

    with pytest.raises(MsrResponseError):
        await client.get_albums()

    assert len(session.calls) == 1


async def test_unknown_route_html_404(client_factory):
    client, session = client_factory(FakeResponse(404, text="<h1>404 Not Found</h1>", json_error=True))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.request("/api/nope")

    error = excinfo.value
    assert error.status == 404
    assert error.retryable is False
    assert "404 Not Found" in error.message
    assert len(session.calls) == 1


async def test_non_json_200(client_factory):
    client, _ = client_factory(FakeResponse(200, text="not json", json_error=True))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    assert excinfo.value.status == 200
    assert "not json" in excinfo.value.message


async def test_json_array_body_is_rejected(client_factory):
    client, _ = client_factory(FakeResponse(200, body=[]))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    assert "expected a JSON object" in excinfo.value.message


async def test_business_error_code(client_factory):
    client, _ = client_factory(FakeResponse(200, body={"code": 500, "msg": "boom", "data": {}}))

    with pytest.raises(MsrError) as excinfo:
        await client.get_albums()

    error = excinfo.value
    assert error.code == 500
    assert error.message == "boom"
    assert error.type == "api"
    assert error.retryable is False


async def test_envelope_without_data(client_factory):
    client, _ = client_factory(FakeResponse(200, body={"code": 0, "msg": ""}))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    assert "no data field" in excinfo.value.message


async def test_envelope_without_code(client_factory):
    client, _ = client_factory(FakeResponse(200, body={"msg": "weird"}))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    assert "weird" in excinfo.value.message


def test_response_error_retryable_only_for_5xx():
    assert MsrResponseError("/x", 500).retryable is True
    assert MsrResponseError("/x", 503).retryable is True
    assert MsrResponseError("/x", 400).retryable is False
    assert MsrResponseError("/x", 404).retryable is False
    assert MsrResponseError("/x", None).retryable is False


def test_not_found_error_defaults():
    error = MsrNotFoundError("/api/x")

    assert error.code == 104
    assert error.message == "the requested resource does not exist"
    assert "code=104" in str(error)


def test_format_message_handles_all_shapes():
    assert _format_message(None) == ""
    assert _format_message("") == ""
    assert _format_message("plain text") == "plain text"
    assert _format_message('[{"message":"required","field":"keyword","code":"missing_field"}]') == (
        "keyword: required (missing_field)"
    )
    assert _format_message('[{"message":"x"}]') == "x"
    assert _format_message('["a","b"]') == "a; b"
    assert _format_message("not json") == "not json"
    assert _format_message('{"a": 1}') == '{"a": 1}'


async def test_lyric_fetch_http_error(client_factory):
    payload = load_fixture("song_with_lyric.json")
    client, _ = client_factory(
        FakeResponse(body=payload),
        FakeResponse(404, text="missing", json_error=True),
    )

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_lyrics(payload["data"]["cid"])

    assert excinfo.value.status == 404
    assert "missing" in excinfo.value.message


async def test_lyric_fetch_non_text_body(client_factory):
    payload = load_fixture("song_with_lyric.json")
    bad_response = cast(Any, SimpleNamespace(status_code=200, text=123))
    client, _ = client_factory(FakeResponse(body=payload), bad_response)

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_lyrics(payload["data"]["cid"])

    assert "not text" in excinfo.value.message


async def test_error_body_is_json_array(client_factory):
    client, _ = client_factory(
        FakeResponse(500, body=["oops"]),
        FakeResponse(500, body=["oops"]),
        FakeResponse(500, body=["oops"]),
    )

    with pytest.raises(MsrResponseError) as excinfo:
        await client.get_albums()

    assert "oops" in excinfo.value.message


async def test_empty_error_body(client_factory):
    client, _ = client_factory(FakeResponse(404, text="", json_error=True))

    with pytest.raises(MsrResponseError) as excinfo:
        await client.request("/api/nope")

    assert excinfo.value.message == "response body is empty"
