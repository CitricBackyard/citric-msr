"""测试共用 fixture。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import pytest

from citric_msr import MsrClient, MsrConfig
from tests.helpers import FakeResponse, FakeSession


@pytest.fixture
def client_factory() -> Callable[..., tuple[MsrClient, FakeSession]]:
    """建一个注入了假会话的客户端。

    用法：``client, session = client_factory(FakeResponse(body=...), ...)``。
    """

    def make(
        *responses: FakeResponse | BaseException,
        config: MsrConfig | None = None,
    ) -> tuple[MsrClient, FakeSession]:
        client = MsrClient(config if config is not None else MsrConfig(transport_backoff=0.0))
        session = FakeSession(list(responses))
        client._session = cast(Any, session)
        return client, session

    return make
