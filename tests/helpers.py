"""测试用的假会话与 fixture 读取。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> Any:
    """读取 ``tests/fixtures`` 下的 JSON。"""

    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FakeResponse:
    """只实现客户端用到的 ``status_code`` / ``json()`` / ``text``。"""

    def __init__(
        self,
        status_code: int = 200,
        body: Any = None,
        *,
        text: str | None = None,
        json_error: bool = False,
    ) -> None:
        self.status_code = status_code
        self._body = body
        self._json_error = json_error
        if text is not None:
            self.text = text
        elif body is None:
            self.text = ""
        else:
            self.text = json.dumps(body, ensure_ascii=False)

    def json(self) -> Any:
        if self._json_error:
            raise ValueError("not JSON")
        return self._body


class FakeSession:
    """按调用顺序返回预置响应；元素是异常时直接抛出。"""

    def __init__(self, responses: list[FakeResponse | BaseException]) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, dict[str, str] | None]] = []
        self.closed = False

    async def get(self, url: str, params: dict[str, str] | None = None) -> FakeResponse:
        self.calls.append((url, params))
        item = self._responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    async def close(self) -> None:
        self.closed = True
