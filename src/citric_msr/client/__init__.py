"""异步客户端入口。

接口没有鉴权，客户端只负责 HTTP、重试与响应信封；返回值是接口的 ``data``，类型由
:mod:`citric_msr.types` 里的 ``TypedDict`` 标注。需要未封装的路由时直接调用
:meth:`MsrClient.request`。
"""

from __future__ import annotations

from ..errors import MsrError, MsrNotFoundError, MsrResponseError, MsrTransportError
from ._catalog import _CatalogApi
from ._news import _NewsApi
from ._search import _SearchApi

__all__ = [
    "MsrClient",
    "MsrError",
    "MsrNotFoundError",
    "MsrResponseError",
    "MsrTransportError",
]


class MsrClient(_CatalogApi, _NewsApi, _SearchApi):
    """塞壬唱片 API 的异步客户端。

    可以当异步上下文管理器用：``async with MsrClient() as client: ...``，
    退出时关掉会话。一个客户端实例绑定一个事件循环，不要跨线程或跨
    ``asyncio.run`` 复用。

    :param config: 配置；不传就用默认值。
    """

    async def __aenter__(self) -> MsrClient:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.close()
