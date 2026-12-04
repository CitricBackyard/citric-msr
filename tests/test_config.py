"""配置校验。"""

from __future__ import annotations

from typing import Any

import pytest

from citric_msr import MsrConfig
from citric_msr.config import DEFAULT_BASE_URL


def config_with(**kwargs: Any) -> MsrConfig:
    """绕过静态类型检查，专门验证运行时的参数校验。"""

    return MsrConfig(**kwargs)


def test_defaults():
    config = MsrConfig()

    assert config.base_url == DEFAULT_BASE_URL
    assert config.impersonate == "chrome"
    assert config.timeout == 20.0
    assert config.transport_retries == 2
    assert config.transport_backoff == 1.0
    assert config.proxy is None
    assert config.verify is True
    assert config.headers == {}


def test_base_url_is_normalised():
    config = MsrConfig(base_url="https://example.com/")

    assert config.base_url == "https://example.com"


@pytest.mark.parametrize(
    "base_url",
    ["", "example.com", "ftp://example.com", "https://", "  "],
)
def test_invalid_base_url(base_url):
    with pytest.raises(ValueError):
        config_with(base_url=base_url)


def test_non_string_base_url():
    with pytest.raises(TypeError):
        config_with(base_url=123)


def test_timeout_must_be_positive():
    with pytest.raises(ValueError):
        config_with(timeout=0)
    with pytest.raises(TypeError):
        config_with(timeout=True)


@pytest.mark.parametrize("name", ["transport_retries", "transport_backoff"])
def test_retry_values_must_be_non_negative(name):
    with pytest.raises(ValueError):
        config_with(**{name: -1})
    with pytest.raises(TypeError):
        config_with(**{name: True})


def test_impersonate_must_be_a_string():
    assert MsrConfig(impersonate="").impersonate == ""
    with pytest.raises(TypeError):
        config_with(impersonate=1)


def test_proxy_empty_string_becomes_none():
    assert MsrConfig(proxy="").proxy is None
    assert MsrConfig(proxy="http://127.0.0.1:7890").proxy == "http://127.0.0.1:7890"
    with pytest.raises(TypeError):
        config_with(proxy=1)


def test_proxy_is_hidden_from_repr():
    config = MsrConfig(proxy="http://proxy-user:placeholder@127.0.0.1:7890")

    assert config.proxy == "http://proxy-user:placeholder@127.0.0.1:7890"
    assert "127.0.0.1" not in repr(config)
    assert "placeholder" not in repr(config)


def test_verify_must_be_bool():
    with pytest.raises(TypeError):
        config_with(verify="yes")


def test_headers_are_validated_and_copied():
    headers = {"X-Test": "1"}
    config = MsrConfig(headers=headers)
    headers["X-Test"] = "2"

    assert config.headers == {"X-Test": "1"}
    assert "X-Test" not in repr(config)

    with pytest.raises(TypeError):
        config_with(headers={"X-Test": 1})
    with pytest.raises(TypeError):
        config_with(headers=[])
