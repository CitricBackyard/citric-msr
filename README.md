# Citric MSR

塞壬唱片（Monster Siren）web API 的异步 Python 客户端。基于 `curl-cffi`，返回接口
`data` 并用 `TypedDict` 标注类型；不需要登录，也不读写用户目录。

- Python 3.12+，运行时只依赖 `curl-cffi`
- 覆盖站点在用的 12 个数据接口
- 新闻与搜索带游标翻页迭代器，歌词返回原样 LRC 文本
- 面向服务端、桌面端或脚本（API 没有 CORS 头）

## 安装

```bash
uv add "citric-msr @ git+https://github.com/CitricBackyard/citric-msr.git"
```

## 快速上手

```python
import asyncio

from citric_msr import MsrClient


async def main() -> None:
    async with MsrClient() as client:
        albums = await client.get_albums()
        song = await client.get_song(albums[0]["cid"])
        print(song["name"], song["sourceUrl"])

        async for news in client.iter_news():
            print(news["date"], news["title"])
            break


asyncio.run(main())
```

返回值是接口的 `data`，运行时就是普通 `dict`；`artistes` / `artists` 两套拼写按接口
原样保留。需要未封装的路由时用 `await client.request("/api/...", params={...})`。

## 接口

| 分类 | 方法 |
| --- | --- |
| 专辑 / 歌曲 | `get_albums`、`get_album_info`、`get_album_detail`、`get_songs`、`get_song`、`get_song_url` |
| 新闻 / 推荐 | `get_news`、`iter_news`、`get_news_detail`、`get_recommends`、`get_fontset` |
| 搜索 | `search`、`search_albums`、`search_news`、`iter_search_albums`、`iter_search_news` |
| 歌词 / 低层 | `get_lyrics`、`request` |

完整签名、配置和错误说明见 [docs/guide.md](docs/guide.md)。

## 注意

- `sourceUrl` 是带过期时间的签名 URL，播放或下载前重新取一次。
- `mvUrl` / `mvCoverUrl` 在当前数据里恒为 `null`，字段保留是为了接口兼容。
- Windows 默认 Proactor 事件循环下 `curl-cffi` 会打一条 `CurlCffiWarning`，功能正常。
- 接口没有鉴权，不需要 cookie；登录相关功能走站点自己的 `hg_web_sdk`，不在本库范围内。

## 开发

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

真实网络测试默认跳过，需要时设 `CITRIC_MSR_LIVE=1`：

```bash
CITRIC_MSR_LIVE=1 uv run pytest -m live --no-cov
```

## 文档

- [使用指南](docs/guide.md)：方法细节、分页、类型与测试
- [API 调查](docs/research/api.md)：12 个接口的字段、错误码、分页与媒体 URL 事实

## License

MIT，见 [LICENSE](LICENSE)。
