# 使用指南

`citric-msr` 是 async-only 客户端：一个 `MsrClient` 绑定一个事件循环，退出时用
`async with` 关掉会话。接口没有鉴权，所以没有 cookie 或登录流程。

```python
import asyncio

from citric_msr import MsrClient


async def main() -> None:
    async with MsrClient() as client:
        albums = await client.get_albums()
        print(albums[0]["name"])


asyncio.run(main())
```

## 方法

所有 `cid` 参数都接受 `str` 或 `int`；内部会转成字符串，并挡掉 `/`、`?`、`#`。
`keyword` 会去掉首尾空白，空串抛 `ValueError`，和网页端提交前的 `trim()` 一致。

### 专辑与歌曲

| 方法 | 返回 | 说明 |
| --- | --- | --- |
| `await client.get_albums()` | `list[AlbumBrief]` | 全部专辑，一次返回 |
| `await client.get_album_info(cid)` | `AlbumInfo` | 元数据与 `artistes`，没有歌曲列表 |
| `await client.get_album_detail(cid)` | `AlbumDetail` | 元数据与 `songs`，没有 `artistes` |
| `await client.get_songs()` | `SongsData` | 全部歌曲与 `autoplay` |
| `await client.get_song(cid)` | `SongDetail` | 音频、歌词、MV 字段 |
| `await client.get_song_url(cid)` | `str` | 重新取详情后返回 `sourceUrl` |
| `await client.get_lyrics(cid)` | `str` | 原样 LRC 文本；无歌词抛 `MsrNotFoundError` |

专辑元数据和歌曲列表被服务端拆成两个接口，需要完整信息时各取一次：

```python
info = await client.get_album_info(cid)
detail = await client.get_album_detail(cid)
songs = detail["songs"]  # info 里没有 songs，detail 里没有 artistes
```

`get_song()` 返回的 `sourceUrl` 是带过期时间的签名 URL。`get_song_url()` 只是
`get_song()` 的薄封装，仍然会发请求，适合播放或下载前现取。

### 新闻与推荐

| 方法 | 返回 | 说明 |
| --- | --- | --- |
| `await client.get_news(*, last_cid=None)` | `Page[NewsSummary]` | 一页 10 条 |
| `client.iter_news()` | `AsyncIterator[NewsSummary]` | 配合 `async for` 自动翻页 |
| `await client.get_news_detail(cid)` | `NewsDetail` | `content` 是原始 HTML |
| `await client.get_recommends()` | `list[Recommend]` | 首页推荐位 |
| `await client.get_fontset()` | `dict[str, FontSet]` | 站点字体表 |

`Page` 是 `{"list": [...], "end": bool}`。`end=True` 表示没有下一页；否则把
`list[-1]["cid"]` 作为 `last_cid` 继续请求。`iter_news()` 内部就是这么做的。

### 搜索

| 方法 | 返回 | 说明 |
| --- | --- | --- |
| `await client.search(keyword)` | `SearchData` | 专辑与新闻各第一页，各 10 条 |
| `await client.search_albums(keyword, *, last_cid=None)` | `Page[AlbumSearchItem]` | 只搜专辑 |
| `await client.search_news(keyword, *, last_cid=None)` | `Page[NewsSummary]` | 只搜新闻 |
| `client.iter_search_albums(keyword)` | `AsyncIterator[AlbumSearchItem]` | 配合 `async for` 自动翻页 |
| `client.iter_search_news(keyword)` | `AsyncIterator[NewsSummary]` | 配合 `async for` 自动翻页 |

聚合搜索本身不接收游标；要翻某一边，改用对应的单类搜索接口。搜索大小写不敏感，
按子串匹配；`+` 和 `?` 会触发服务端 500，客户端不额外转义。

### 低层请求

```python
data = await client.request("/api/albums")
page = await client.request("/api/news", params={"lastCid": "027729"})
```

`request()` 返回信封里的 `data`，失败同样抛 `MsrError` 家族。路径可以写
`/api/...`，也可以直接给绝对 URL。

## 类型

响应类型在 `citric_msr.types`，全部是 `TypedDict`：

- 运行时是普通 `dict`，未声明的字段原样保留，不做运行时校验。
- `Page[T]` 是泛型 `TypedDict`，`SearchData.albums` 是 `Page[AlbumSearchItem]`。
- `SongDetail.lyricUrl` / `mvUrl` / `mvCoverUrl` 是 `str | None`。
- `Recommend.type` 是 `int`：`1` 专辑、`2` 新闻、`3` 外链，`data` 的含义随类型变化。

不做 pydantic 校验是有意的：接口新增字段时硬校验会把新字段变成错误。需要严格模型时，
可以在外部用 `TypeAdapter` 包同一套 `TypedDict`，或者只把校验结果当断言、仍使用原始
`dict`。

## 分页

只有 `/api/news`、`/api/search/album`、`/api/search/news` 支持游标分页，每页固定
10 条。`/api/albums` 和 `/api/songs` 一次返回全量，`page` 参数是服务端的校验残留，
任何值都会返回 HTTP 400，客户端没有暴露它。

迭代器会处理服务端偶尔多出的一页空结果：`end` 为 `false` 但 `list` 为空时也会停止，
不会空转。

## 错误处理

```python
from citric_msr import MsrError, MsrNotFoundError, MsrResponseError

try:
    song = await client.get_song("doesnotexist")
except MsrNotFoundError:
    print("没有这首歌")
except MsrResponseError as exc:
    print("HTTP", exc.status, exc.message)
except MsrError as exc:
    print("接口错误", exc.code, exc.message)
```

| 类型 | 何时 |
| --- | --- |
| `MsrError` | 接口回了 JSON，但 `code != 0` |
| `MsrNotFoundError` | `code=104`，资源不存在；同时是 `LookupError` |
| `MsrResponseError` | HTTP 非 200，或 body 不是 JSON 对象；`status` 是 HTTP 状态码 |
| `MsrTransportError` | 请求没发出去或没收到响应 |

网络层失败与 5xx 会按 `transport_retries` / `transport_backoff` 重试；400、404、104
不重试。参数错误（空 cid、空关键字、非法配置）仍然是 `ValueError` / `TypeError`。

## 配置

```python
from citric_msr import MsrClient, MsrConfig

config = MsrConfig(
    base_url="https://monster-siren.hypergryph.com",
    impersonate="chrome",
    timeout=15.0,
    transport_retries=2,
    transport_backoff=1.0,
    proxy="http://127.0.0.1:7890",
    headers={"User-Agent": "my-app"},
)
client = MsrClient(config)
```

配置在构造时校验类型与范围；`impersonate` 是否受 `curl-cffi` 支持、代理地址是否可用，
要等首次建会话或请求时才暴露。`base_url` 末尾的斜杠会被去掉；`proxy` 传空串等价于
`None`。`headers` 会被复制一份，避免调用方后续修改。

## 注意事项

- **短时效 URL**：`SongDetail.sourceUrl` 的路径里带过期时间，探测时约 3 小时。不要
  把它写进数据库或长期缓存；播放/下载前重新取。
- **MV 字段恒为空**：`mvUrl` / `mvCoverUrl` 在 944 首歌里全是 `null`，字段保留是为了
  接口兼容。
- **字段拼写**：专辑接口用 `artistes`，歌曲接口用 `artists`；按接口原样保留。
- **没有 CORS**：API 响应没有 `Access-Control-Allow-Origin`，浏览器跨域 fetch 读不到；
  本库面向服务端、桌面端和脚本。
- **Windows 事件循环**：Proactor 下 `curl-cffi` 会打一条 `CurlCffiWarning`，功能正常。
  想消除它可以在入口设置 `asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())`。
- **不要跨线程 / 跨 `asyncio.run` 复用客户端**；用完关掉会话。

## 测试

```bash
uv run pytest                    # 单元测试（当前 100%，闸门 85%）
CITRIC_MSR_LIVE=1 uv run pytest -m live --no-cov   # 真实网络测试
```

单元测试使用 `tests/fixtures` 里的真实响应（已裁剪），假会话按顺序返回预置响应，
覆盖错误映射、重试与游标翻页；覆盖率闸门在 `pyproject.toml` 里，当前实测 100%。
