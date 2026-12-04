"""塞壬唱片 API 的异步 Python 客户端。

- :class:`MsrClient`：带重试与浏览器指纹的异步客户端，高层方法返回接口的 ``data``；
- :class:`MsrConfig`：超时、指纹、代理与重试配置；
- :class:`MsrError`：所有接口错误的基类，子类分出网络层、HTTP 响应与"没找到"；
- :mod:`citric_msr.types`：响应的 ``TypedDict`` 定义。

库本身不读配置文件、不写用户目录；接口没有鉴权，也不需要登录态。
"""

from . import types
from .client import MsrClient, MsrError, MsrNotFoundError, MsrResponseError, MsrTransportError
from .config import MsrConfig
from .types import (
    AlbumBrief,
    AlbumDetail,
    AlbumInfo,
    AlbumSearchItem,
    AlbumSong,
    Cover,
    FontSet,
    JsonValue,
    NewsDetail,
    NewsSummary,
    Page,
    Recommend,
    SearchData,
    SongBrief,
    SongDetail,
    SongsData,
)

#: 版本号；pyproject.toml 里的 version 需要和这里保持一致。
__version__ = "0.1.0"

__all__ = [
    "AlbumBrief",
    "AlbumDetail",
    "AlbumInfo",
    "AlbumSearchItem",
    "AlbumSong",
    "Cover",
    "FontSet",
    "JsonValue",
    "MsrClient",
    "MsrConfig",
    "MsrError",
    "MsrNotFoundError",
    "MsrResponseError",
    "MsrTransportError",
    "NewsDetail",
    "NewsSummary",
    "Page",
    "Recommend",
    "SearchData",
    "SongBrief",
    "SongDetail",
    "SongsData",
    "__version__",
    "types",
]
