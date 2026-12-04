"""传输层：会话、重试、响应信封解析与错误映射。"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from curl_cffi import requests as cffi_requests
from curl_cffi.requests.exceptions import RequestException

from ..config import MsrConfig
from ..errors import NOT_FOUND_CODE, MsrError, MsrNotFoundError, MsrResponseError, MsrTransportError
from ..types.common import JsonValue
from ._helpers import _backoff

if TYPE_CHECKING:
    from curl_cffi.requests import AsyncSession, Response

logger = logging.getLogger(__name__)

__all__ = ["_ClientCore"]


class _ClientCore:
    """会话与请求逻辑，不含具体接口方法。"""

    def __init__(self, config: MsrConfig | None = None) -> None:
        self.config = config if config is not None else MsrConfig()
        self._session: AsyncSession | None = None

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.config.base_url!r})"

    # ---- 会话 ------------------------------------------------------------ #

    def _ensure_session(self) -> AsyncSession:
        if self._session is None:
            self._session = cffi_requests.AsyncSession(
                timeout=self.config.timeout,
                impersonate=self.config.impersonate or None,
                verify=self.config.verify,
                proxy=self.config.proxy,
                headers={"Accept": "application/json", **self.config.headers},
            )
        return self._session

    async def close(self) -> None:
        """关掉底层会话；重复调用是安全的。"""

        session, self._session = self._session, None
        if session is not None:
            try:
                await session.close()
            except Exception as exc:  # pragma: no cover - 关闭失败不该盖住真正的错误
                logger.debug("failed to close the Monster Siren session: %s", exc)

    # ---- 请求 ------------------------------------------------------------ #

    async def request(self, path: str, *, params: Mapping[str, Any] | None = None) -> JsonValue:
        """请求一个 JSON 接口，返回信封里的 ``data``。

        ``path`` 可以写 ``/api/albums``，也可以直接给绝对 URL。失败一律抛
        :class:`~citric_msr.errors.MsrError` 家族；网络层与 5xx 会按配置退避重试。
        """

        query = {str(key): str(value) for key, value in (params or {}).items() if value is not None}
        url = self._url(path)
        response = await self._get_with_retries(url, query, route=path)
        return self._unwrap(response, path)

    async def _fetch_text(self, url: str) -> str:
        """取一个纯文本资源（目前只有歌词）。"""

        response = await self._get_with_retries(url, None, route=url)
        if response.status_code != 200:
            raise _response_error(response, url)
        text = response.text
        if not isinstance(text, str):
            raise MsrResponseError(url, response.status_code, "response body is not text")
        return text

    def _url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.config.base_url}{path}"

    async def _send(self, url: str, params: Mapping[str, str] | None) -> Response:
        session = self._ensure_session()
        return await session.get(url, params=dict(params) if params else None)

    async def _get_with_retries(
        self,
        url: str,
        params: Mapping[str, str] | None,
        *,
        route: str,
    ) -> Response:
        """发 GET；网络层失败和 5xx 各按 ``transport_retries`` 退避重试。"""

        attempts = self.config.transport_retries + 1
        for attempt in range(attempts):
            try:
                response = await self._send(url, params)
            except RequestException as exc:
                error: MsrError = MsrTransportError(route, message=str(exc))
            else:
                if response.status_code < 500:
                    return response
                error = _response_error(response, route)

            if not error.retryable or attempt + 1 >= attempts:
                raise error

            delay = _backoff(self.config.transport_backoff, attempt)
            logger.debug("%s failed, retrying in %.1fs", route, delay)
            await asyncio.sleep(delay)

        raise AssertionError("unreachable")  # pragma: no cover

    # ---- 信封 ------------------------------------------------------------ #

    def _unwrap(self, response: Response, route: str) -> JsonValue:
        status = response.status_code
        if status != 200:
            raise _response_error(response, route)

        body = _json_object(response, route, status)
        code = body.get("code")
        message = _format_message(body.get("msg"))

        if code == 0:
            if "data" not in body:
                raise MsrResponseError(route, status, "response envelope has no data field")
            return body["data"]
        if code == NOT_FOUND_CODE:
            raise MsrNotFoundError(route, message)
        if code is None:
            raise MsrResponseError(route, status, message or "response envelope has no code")
        raise MsrError(route, code, message)


def _response_error(response: Response, route: str) -> MsrResponseError:
    """把 ``status_code`` 与错误 body 一起打包成 :class:`MsrResponseError`。"""

    return MsrResponseError(route, response.status_code, _body_message(response))


def _json_object(response: Response, route: str, status: int) -> dict[str, Any]:
    try:
        body = response.json()
    except (ValueError, UnicodeDecodeError) as exc:
        raise MsrResponseError(route, status, _text_snippet(response)) from exc
    if not isinstance(body, dict):
        raise MsrResponseError(route, status, f"expected a JSON object, got {type(body).__name__}")
    return body


def _body_message(response: Response) -> str:
    """从错误响应里提取可读信息；不是 JSON 就退回文本片段。"""

    try:
        body = response.json()
    except (ValueError, UnicodeDecodeError):
        return _text_snippet(response)
    if isinstance(body, dict):
        return _format_message(body.get("msg")) or _text_snippet(response)
    return _text_snippet(response)


def _text_snippet(response: Response, limit: int = 200) -> str:
    text = (response.text or "").strip()
    if not text:
        return "response body is empty"
    return text if len(text) <= limit else f"{text[:limit]}..."


def _format_message(raw: Any) -> str:
    """把服务端的 ``msg`` 整理成人话。

    参数校验失败时 ``msg`` 是一个 JSON 字符串（数组里是 field / message / code），
    这里展开成 ``field: message (code)``；普通字符串原样返回。
    """

    if not isinstance(raw, str) or not raw.strip():
        return ""
    text = raw.strip()
    try:
        parsed = json.loads(text)
    except ValueError:
        return text
    if not isinstance(parsed, list):
        return text

    parts: list[str] = []
    for item in parsed:
        if isinstance(item, dict):
            field = item.get("field")
            message = item.get("message")
            code = item.get("code")
            detail = ": ".join(str(value) for value in (field, message) if value)
            if code:
                detail = f"{detail} ({code})" if detail else str(code)
            if detail:
                parts.append(detail)
        elif item:
            parts.append(str(item))
    return "; ".join(parts) or text
