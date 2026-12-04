"""异常层级。

接口相关的失败都归到 :class:`MsrError` 下，调用方一处 ``except`` 就能兜住，再按
:attr:`MsrError.type` / :attr:`MsrError.retryable` 分流。参数写错（空 cid、空关键字）
仍然抛 :class:`ValueError`，那是调用方的代码问题，不该和服务端状况混在一起。
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "MsrError",
    "MsrNotFoundError",
    "MsrResponseError",
    "MsrTransportError",
]

#: 资源不存在时服务端返回的业务码（HTTP 状态仍是 200）。
NOT_FOUND_CODE = 104


class MsrError(RuntimeError):
    """所有接口错误的基类。

    直接实例化表示业务错误：接口回了 JSON，但 ``code`` 不是成功。子类分出
    :class:`MsrResponseError`（HTTP 非 200 或响应不是 JSON）与
    :class:`MsrTransportError`（请求没发出去）。

    :param route: 出错时请求的路径或 URL。
    :param code: 接口返回的 ``code``；HTTP / 网络层错误时为 ``None``。
    :param message: 接口或网络层给的原始说明；没有就留空。
    """

    type: str = "api"

    def __init__(self, route: str, code: Any = None, message: str = "") -> None:
        self.route = route
        self.code = code
        self.message = message
        super().__init__(self._describe())

    def _describe(self) -> str:
        detail = self.message or "the API gave no reason"
        return f"Monster Siren API {self.route} failed (code={self.code}): {detail}"

    @property
    def retryable(self) -> bool:
        """换个时间再发一次有没有意义。业务错误默认不重试。"""

        return False


class MsrNotFoundError(MsrError, LookupError):
    """接口正常回答了，但要的专辑 / 歌曲 / 新闻不存在（``code=104``）。"""

    type = "not_found"

    def __init__(self, route: str, message: str = "") -> None:
        super().__init__(
            route,
            NOT_FOUND_CODE,
            message or "the requested resource does not exist",
        )


class MsrResponseError(MsrError):
    """收到了 HTTP 响应，但状态不是 200，或 body 不是预期的 JSON 对象。

    ``status`` 是 HTTP 状态码。400 多为参数校验失败，404 多为路由写错，
    5xx 是服务端问题、算可重试。
    """

    type = "response"

    def __init__(self, route: str, status: int | None, message: str = "") -> None:
        self.status = status
        super().__init__(route, None, message)

    def _describe(self) -> str:
        if self.status is None:
            reason = "response is not a JSON object"
        elif self.status == 404:
            reason = "HTTP 404: the route may not exist or may be offline"
        else:
            reason = f"HTTP {self.status}"
        detail = self.message or "no response body"
        return f"Monster Siren API {self.route} failed ({reason}): {detail}"

    @property
    def retryable(self) -> bool:
        return isinstance(self.status, int) and self.status >= 500


class MsrTransportError(MsrError):
    """请求没发出去或没收到响应：连接被重置、超时、DNS 失败。可以退避重试。"""

    type = "transport"

    def _describe(self) -> str:
        detail = self.message or "the request failed before a response arrived"
        return f"Monster Siren API {self.route} failed (transport): {detail}"

    @property
    def retryable(self) -> bool:
        return True
