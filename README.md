# Citric MSR

An async, typed Python client for the Monster Siren Records (MSR) web API.
It is built on `curl-cffi`, returns the API's raw `data` payloads with
`TypedDict` annotations, and does not require a login or touch user
configuration. The `MSR` in `citric-msr` stands for Monster Siren Records.

- Python 3.12+
- Only runtime dependency: `curl-cffi`
- Covers the 12 data endpoints used by the site
- Cursor iterators for news and search; raw LRC lyrics
- Intended for servers, desktop apps, and scripts (the API has no CORS headers)

## Installation

```bash
uv add "citric-msr @ git+https://github.com/CitricBackyard/citric-msr.git"
```

## Quick start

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

Methods return the API envelope's `data` field. At runtime it is a plain
`dict`; field names keep the API's spelling, including both `artistes` and
`artists`. For an unwrapped route, call
`await client.request("/api/...", params={...})`.

## API

| Group | Methods |
| --- | --- |
| Albums / songs | `get_albums`, `get_album_info`, `get_album_detail`, `get_songs`, `get_song`, `get_song_url` |
| News / recommendations | `get_news`, `iter_news`, `get_news_detail`, `get_recommends`, `get_fontset` |
| Search | `search`, `search_albums`, `search_news`, `iter_search_albums`, `iter_search_news` |
| Lyrics / low level | `get_lyrics`, `request` |

See [docs/guide.md](docs/guide.md) for full signatures, configuration, and
error handling.

## Notes

- `sourceUrl` is a signed CDN URL with a short lifetime. Fetch the song again
  before playing or downloading it.
- `mvUrl` and `mvCoverUrl` are always `null` in the current data. The fields
  are kept for API compatibility.
- On Windows, `curl-cffi` emits a `CurlCffiWarning` under the default Proactor
  event loop. It is harmless.
- The API has no authentication, so no cookies are needed. Login-related
  features are handled by the site's own `hg_web_sdk` and are out of scope.

## Development

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

Live network tests are skipped by default. Enable them with
`CITRIC_MSR_LIVE=1`:

```bash
CITRIC_MSR_LIVE=1 uv run pytest -m live --no-cov
```

## Docs

- [Usage guide](docs/guide.md): methods, pagination, types, and tests
- [API investigation](docs/research/api.md): endpoint fields, error codes,
  pagination, and media URL behavior

## Copyright and disclaimer

Monster Siren Records and all music, artwork, text, and other content served
by https://monster-siren.hypergryph.com are the property of Shanghai Hypergryph
Network Technology Co., Ltd. and/or their respective rights holders. This
project is an unofficial client, is not affiliated with or endorsed by
Hypergryph, and does not redistribute any of that content. Use it at your own risk and comply with
the source site's terms.

The MIT license applies to this client only; it does not grant any rights to
the fetched content.

## License

MIT, see [LICENSE](LICENSE).
