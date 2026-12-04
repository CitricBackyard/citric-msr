"""客户端配置。

:class:`MsrConfig` 是一个普通 dataclass：不读环境变量、不读配置文件、不碰用户目录。
接口本身没有鉴权，因此这里没有 cookie / token 之类的登录态字段。``curl-cffi`` 默认
会读取 ``http_proxy`` / ``https_proxy``；需要显式代理时用 ``proxy``。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from ._validation import require_int, require_number, require_str

__all__ = ["MsrConfig"]

#: 线上接口基址。
DEFAULT_BASE_URL = "https://monster-siren.hypergryph.com"


@dataclass(slots=True)
class MsrConfig:
    """塞壬唱片客户端配置。"""

    base_url: str = DEFAULT_BASE_URL
    """接口基址；末尾斜杠会被去掉。自建反代或镜像时改这里。"""

    impersonate: str = "chrome"
    """``curl-cffi`` 的浏览器指纹；空串表示不伪装。

    站点本身不校验指纹，保留浏览器指纹是为了和网页端行为一致，也方便以后遇到风控。
    """

    timeout: float = 20.0
    """单次请求超时（秒）。"""

    transport_retries: int = 2
    """网络层失败与 5xx 的重试次数。"""

    transport_backoff: float = 1.0
    """网络层重试的起始退避（秒），每次翻倍。"""

    proxy: str | None = field(default=None, repr=False)
    """显式代理，例如 ``http://127.0.0.1:17890``；``None`` 时交给 curl / 环境变量。

    ``repr`` 里不显示，避免把代理地址里的账号密码打进日志。
    """

    verify: bool = True
    """是否校验 TLS 证书。"""

    headers: dict[str, str] = field(default_factory=dict, repr=False)
    """额外的默认请求头，会合并进会话。"""

    def __post_init__(self) -> None:
        base = require_str(self.base_url, name="base_url").strip().rstrip("/")
        parts = urlsplit(base)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            raise ValueError(f"base_url must be an absolute http(s) URL, got {self.base_url!r}")
        self.base_url = base

        require_str(self.impersonate, name="impersonate", allow_empty=True)
        require_number(self.timeout, name="timeout", minimum=0, exclusive=True)
        require_int(self.transport_retries, name="transport_retries", minimum=0)
        require_number(self.transport_backoff, name="transport_backoff", minimum=0)

        if self.proxy is not None:
            proxy = require_str(self.proxy, name="proxy", allow_empty=True)
            self.proxy = proxy or None
        if not isinstance(self.verify, bool):
            raise TypeError(f"verify must be a bool, got {type(self.verify).__name__}")
        if not isinstance(self.headers, dict):
            raise TypeError(f"headers must be a dict, got {type(self.headers).__name__}")
        for key, value in self.headers.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise TypeError("headers keys and values must be strings")
        self.headers = dict(self.headers)
