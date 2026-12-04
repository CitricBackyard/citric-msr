# 塞壬唱片 API 调查

本文是 `citric-msr` 的接口事实清单，调查对象是线上站点
`https://monster-siren.hypergryph.com` 及其生产前端 bundle。

- 调查时间：2026-12-04
- 生产 bundle：`https://web.hycdn.cn/siren/site/umi.87fedd26.js`（1,333,598 字节，Umi 3 单 chunk）
- 原始响应与全量探测结果：`.research/`（已加入 `.gitignore`，不入库）

## 结论速览

- 站点自身的音乐与资讯数据 API 共 12 个路径，全部是 `GET`，没有鉴权、cookie、签名或
  特殊请求头。
- 站点里的登录与用户信息走外部 `hg_web_sdk`（`web.hycdn.cn/hg_web_sdk`），不在这 12 个
  路径里，本文不涉及。
- 成功响应统一为 `{"code": 0, "msg": "", "data": ...}`。
- 专辑信息被拆成两个接口：`/data` 返回元数据与 `artistes`，`/detail` 返回元数据与
  `songs`，两边字段互补。
- 分页只有一种形式：`lastCid` 游标，每页 10 条，用于 `/api/news` 与两个搜索子接口。
  `/api/albums` 与 `/api/songs` 一次返回全量，没有可用的页码分页。
- 歌曲的 `sourceUrl` 是带过期时间的 CDN 签名 URL，`lyricUrl` 是静态 LRC 地址，
  `mvUrl` / `mvCoverUrl` 在当前全量数据里恒为 `null`。
- API 响应没有 CORS 头，浏览器跨域读不到；这适合用 `curl-cffi` 在服务端或桌面端直接调。

## 证据与方法

静态分析：

- bundle 里所有 `/api/` 字符串共 12 个，集中在两个模块：
  - `tFuX`：`c` = `/api/albums`，`a` = `/api/album/{cid}/data`，`b` = `/api/album/{cid}/detail`
  - `zook`：`a` = `/api/fontset`，`d` = `/api/songs`，`e` = `/api/recommends`，
    `b` = `/api/news`，`c` = `/api/news/{cid}`，`f` = `/api/song/{cid}`，
    `g` = `/api/search`，`h` = `/api/search/album`，`i` = `/api/search/news`
- 请求封装在 `sLmi` 模块，内部是 umi-request，`method` 默认 `GET`，响应按 JSON 解析；
  异常时前端自己返回 `{code: -1}`，这不是服务端行为。
- 前端调用 `getNews` 时把整个 payload 作为 query 传下去，payload 里是 `lastCid`；
  搜索翻页传 `{keyword, lastCid}`。游标语义由这些调用点确认。

线上探测：

- 逐接口请求并保存原始 JSON 到 `.research/api/`。
- 全量拉取 306 个专辑的 `/data`、`/detail`，以及 944 首歌的 `/api/song/{cid}`，
  用于核对字段是否存在、是否可空、媒体 URL 的形态。
- 新闻翻页逐页保存到 `.research/api/news_pages/`，共 10 页。
- 关键边界请求的原始响应在 `.research/api/probes/`。
- 用 curl 默认 UA 即可，去掉 UA、加 `Origin`、发 `POST` 等测试见下。

文中数字与原始文件的对应关系：

| 结论 | 原始证据 |
| --- | --- |
| 12 个接口路径 | bundle 全量 `/api/` 字符串扫描；模块 `tFuX` 与 `zook` |
| 306 个专辑 | `.research/api/albums.json`、`.research/album_details_all.json` |
| 944 首歌 | `.research/api/songs.json`、`.research/album_details_all.json`、`.research/song_details_all.json` |
| 94 条新闻、10 页 | `.research/api/news_pages/page_01.json` 到 `page_10.json` |
| `cate` 分布 | 同上，按 94 条汇总 |
| 187 个歌词、0 个 MV | `.research/song_details_all.json` |
| `page` 参数返回 400 | `.research/api/probes/albums_page2_error.json`、`songs_page2_error.json` |
| 搜索特殊字符返回 500 | `.research/api/probes/search_plus_error.json`、`search_question_error.json` |
| 不存在的 cid 返回 104 | `.research/api/probes/song_notfound.json`、`album_notfound.json` |

## 传输层

| 项目 | 实测结果 |
| --- | --- |
| Base URL | `https://monster-siren.hypergryph.com` |
| 协议 | HTTP/1.1（curl 未协商到 h2） |
| 响应编码 | `application/json; charset=utf-8`，支持 gzip |
| 鉴权 | 无；不需要 cookie、token、Referer、Origin 或特定 UA |
| CORS | 没有 `Access-Control-Allow-Origin`，跨域浏览器请求读不到响应 |
| 缓存 | API 响应没有 `ETag` / `Last-Modified` / `Cache-Control` |
| 方法 | 只接受 GET；对 `/api/albums` 发 POST 返回 404 HTML |
| 未知路径 | `/api/nope` 返回 404 HTML，不是 JSON |
| 其它响应头 | `x-readtime`、`x-xss-protection`、`x-content-type-options`、`x-download-options` |

## 响应信封与错误

成功：

```json
{"code": 0, "msg": "", "data": {}}
```

资源不存在（HTTP 状态仍是 200）：

```json
{"code": 104, "msg": "can‘t find target", "data": {}}
```

参数校验失败（HTTP 400，注意没有 `code` 字段，`msg` 是 JSON 字符串）：

```json
{"msg": "[{\"message\":\"required\",\"field\":\"keyword\",\"code\":\"missing_field\"}]"}
```

服务端异常（HTTP 500，同样是裸 `msg`）：

```json
{"msg": "服务器发生错误"}
```

| 场景 | HTTP | body 形态 |
| --- | --- | --- |
| 成功 | 200 | `{code: 0, msg, data}` |
| cid 不存在 | 200 | `{code: 104, msg: "can‘t find target", data: {}}` |
| 缺少或非法参数 | 400 | `{msg: "<JSON 字符串>"}`，没有 `code` |
| 服务端异常 | 500 | `{msg: "服务器发生错误"}`，没有 `code` |
| 路由不存在 | 404 | HTML |

前端对网络异常统一吞成 `{code: -1}`，因此不能把 `-1` 当作服务端错误码。

## 接口清单

| # | 方法 | 路径 | 参数 | `data` 形态 |
| --- | --- | --- | --- | --- |
| 1 | GET | `/api/albums` | 无 | `AlbumBrief[]` |
| 2 | GET | `/api/album/{cid}/data` | 路径 cid | `AlbumInfo` |
| 3 | GET | `/api/album/{cid}/detail` | 路径 cid | `AlbumDetail` |
| 4 | GET | `/api/songs` | 无 | `{list: SongBrief[], autoplay: str}` |
| 5 | GET | `/api/song/{cid}` | 路径 cid | `SongDetail` |
| 6 | GET | `/api/news` | `lastCid`（可选） | `{list: NewsSummary[], end: bool}` |
| 7 | GET | `/api/news/{cid}` | 路径 cid | `NewsDetail` |
| 8 | GET | `/api/recommends` | 无 | `Recommend[]` |
| 9 | GET | `/api/search` | `keyword` | `{albums: Page<AlbumSearchItem>, news: Page<NewsSummary>}` |
| 10 | GET | `/api/search/album` | `keyword`、`lastCid`（可选） | `Page<AlbumSearchItem>` |
| 11 | GET | `/api/search/news` | `keyword`、`lastCid`（可选） | `Page<NewsSummary>` |
| 12 | GET | `/api/fontset` | 无 | `{Sans-Regular: FontSet, Sans-Bold: FontSet}` |

`Page<T>` 指 `{list: T[], end: bool}`，`end=true` 表示没有下一页。

## 各接口

### 1. `GET /api/albums`

返回全部专辑，共 306 条。没有分页参数可用，顺序由服务端决定（探测时新专辑在前）。

```json
[
  {
    "cid": "0226",
    "name": "星星不愿入睡OST",
    "coverUrl": "https://web.hycdn.cn/siren/pic/20261203/e6144149923a7ae7f55d1a69f6ddcceb.jpg",
    "artistes": ["塞壬唱片-MSR"]
  }
]
```

字段：`cid: str`、`name: str`、`coverUrl: str`、`artistes: list[str]`。
注意这里的字段名是 `artistes`，且没有 `belong`、`intro`、`coverDeUrl`。

### 2. `GET /api/album/{cid}/data`

专辑元数据，含 `artistes`，不含 `songs`。

```json
{
  "cid": "0226",
  "name": "星星不愿入睡OST",
  "intro": "在那个不可思议的夜晚，梦与现实不再泾渭分明。",
  "belong": "arknights",
  "coverUrl": "https://web.hycdn.cn/siren/pic/.../e614....jpg",
  "coverDeUrl": "https://web.hycdn.cn/siren/pic/.../603c....jpg",
  "artistes": ["塞壬唱片-MSR"]
}
```

`cid` 是补零字符串（`0226`），但路径里 `226` 也能命中，响应仍回 `0226`。
`intro` 可能为空串；306 个专辑里 `belong` 全部是 `arknights`；`artistes` 可以是空列表。

### 3. `GET /api/album/{cid}/detail`

专辑元数据，含 `songs`，不含 `artistes`。

```json
{
  "cid": "0226",
  "name": "星星不愿入睡OST",
  "intro": "在那个不可思议的夜晚，梦与现实不再泾渭分明。",
  "belong": "arknights",
  "coverUrl": "https://web.hycdn.cn/siren/pic/.../e614....jpg",
  "coverDeUrl": "https://web.hycdn.cn/siren/pic/.../603c....jpg",
  "songs": [
    {"cid": "514597", "name": "Falling Down into Dreamland", "artistes": ["塞壬唱片-MSR"]}
  ]
}
```

`songs` 里的条目只有 `cid`、`name`、`artistes`，没有 `albumCid`。
全量核对：306 个专辑的 `detail.songs` 合计 944 首，和 `/api/songs` 的集合完全一致。

### 4. `GET /api/songs`

全部歌曲，共 944 首，`autoplay` 是其中一首的 cid（探测期间稳定为 `048794`）。

```json
{
  "list": [
    {"cid": "953931", "name": "Whisper a Secret to Me (Instrumental)", "albumCid": "0226", "artists": ["塞壬唱片-MSR"]}
  ],
  "autoplay": "048794"
}
```

注意这里用 `artists`，不是 `artistes`。

### 5. `GET /api/song/{cid}`

单曲详情，含音频、歌词、MV 字段。

```json
{
  "cid": "953931",
  "name": "Whisper a Secret to Me (Instrumental)",
  "albumCid": "0226",
  "sourceUrl": "https://res01.hycdn.cn/3c5d.../6B12F378/siren/audio/20261203/fe35....wav",
  "lyricUrl": null,
  "mvUrl": null,
  "mvCoverUrl": null,
  "artists": ["塞壬唱片-MSR"]
}
```

全量 944 首的统计：

- `sourceUrl` 全部来自 `res01.hycdn.cn`，其中 761 个 `.wav`、183 个 `.mp3`。
- `lyricUrl` 有 187 个非空，全部来自 `web.hycdn.cn/siren/lyric/`，扩展名 `.lrc`。
- `mvUrl` 与 `mvCoverUrl` 全部为 `null`。

`sourceUrl` 路径里的第二段是十六进制时间戳，看起来是 CDN 签名过期时间。探测时它比
当前时间晚约 3 小时，短时间内重复请求得到的 URL 相同。客户端不应长期缓存这个字段，
播放或下载前重新取一次详情即可。

### 6. `GET /api/news` 与 `GET /api/news/{cid}`

新闻列表，游标分页。

```json
{"code": 0, "msg": "", "data": {"list": [{"cid": "027729", "title": "#AUS小屋", "cate": 8, "date": "2023-04-28"}], "end": false}}
```

- 固定每页 10 条，全量 94 条、10 页。
- 翻页参数是 `lastCid`，取上一页最后一条的 cid。非法或未知游标会回到第一页。
- `page` 参数在这里被忽略。

详情：

```json
{
  "cid": "027729",
  "title": "#AUS小屋",
  "cate": 8,
  "author": "塞壬唱片",
  "content": "<p></p><div class=\"media-wrap image-wrap\"><img ...></div>",
  "date": "2023-04-28"
}
```

`content` 是原始 HTML，可能包含 `<img>`、`<video src="...m3u8">`。
`date` 是 `YYYY-MM-DD` 字符串。

`cate` 观测到的取值与数量：`1`（43 条）、`5`（5 条）、`7`（7 条）、`8`（38 条）、
`11`（1 条）。从样本标题看，`1` 多为新曲或 OST 上架公告，`7` 为演出相关，
`8` 为 AUS 小屋 / D.D.D. PHOTO 一类栏目，`11` 为 D.D.D. 电台。这个语义是推断，
不是官方枚举。

### 7. `GET /api/recommends`

首页推荐位，共 6 条。

```json
{
  "title": "#AUS小屋",
  "coverUrl": "https://web.hycdn.cn/siren/pic/20230228/ba2b....jpg",
  "cover": {"private": false, "path": "siren/pic/20230228/ba2b....jpg"},
  "description": "...",
  "type": 2,
  "data": "750452"
}
```

`type` 的枚举来自前端 bundle：

| type | 含义 | `data` |
| --- | --- | --- |
| 1 | ALBUM | 专辑 cid |
| 2 | NEWS | 新闻 cid |
| 3 | LINK | 外部 URL |

线上 6 条全部是 `type=2`，`data` 都能在 `/api/news/{cid}` 里查到。
`cover.path` 和 `coverUrl` 是同一张图，前者是 CDN 相对路径；`description` 可以为空串。

### 8. `GET /api/search`

聚合搜索，`keyword` 必填，空值返回 400。

```json
{
  "albums": {
    "list": [{"cid": "0226", "name": "星星不愿入睡OST", "belong": "arknights", "coverUrl": "...", "artistes": ["塞壬唱片-MSR"]}],
    "end": true
  },
  "news": {
    "list": [{"cid": "027729", "title": "#AUS小屋", "cate": 8, "date": "2023-04-28"}],
    "end": true
  }
}
```

- 两类结果各取第一页，每页最多 10 条。
- 这个接口本身不接收游标；要继续翻某一边，改用 `/api/search/album` 或
  `/api/search/news`，带上同样的 `keyword` 和 `lastCid`。
- 搜索大小写不敏感（`Radiant` 与 `radiant` 结果相同），按子串匹配名称、标题、艺人等。
  例如 `星` 命中 5 个专辑，`塞壬` 命中 10 个专辑且 `end=false`。
- 关键字原样传给服务端，前端会先 `trim()`。空白和特殊字符的行为不完全可靠：
  单个空格会返回一页结果，结尾带空格会匹配不到，`+` 和 `?` 会触发 500。

### 9. `GET /api/search/album` 与 `GET /api/search/news`

单类搜索 + 游标分页，参数是 `keyword` 与可选的 `lastCid`，返回 `{list, end}`。

搜索专辑条目比 `/api/albums` 多一个 `belong`：

```json
{"cid": "2450", "name": "孤星OST", "belong": "arknights", "coverUrl": "...", "artistes": ["塞壬唱片-MSR"]}
```

游标是上一页最后一条的 cid。未知游标会回退到第一页。

### 10. `GET /api/fontset`

站点字体表，只有两组：

```json
{
  "Sans-Regular": {"tt": "...", "eot": "...", "svg": "...", "woff": "..."},
  "Sans-Bold": {"tt": "...", "eot": "...", "svg": "...", "woff": "..."}
}
```

四个字段都是 `web.hycdn.cn` 上的绝对 URL。

## 数据结构

实现见 [`src/citric_msr/types`](../src/citric_msr/types)：全部是必填的 `TypedDict`，
运行时就是普通 `dict`，字段原样保留，不做运行时校验。字段名、可空性以本文各接口小节
为准。

## 跨接口注意点

1. `cid` 一律是字符串。专辑 cid 可能补零（`0226`），路径查询不要求补零。
2. `artistes` 与 `artists` 混用：专辑与搜索专辑用 `artistes`，歌曲列表与单曲详情用
   `artists`，专辑详情里的歌曲又用 `artistes`。不要统一改名。
3. 专辑元数据和歌曲列表在 `data` / `detail` 两个接口里，需要各取一次；`detail` 不含
   `artistes`。
4. `/api/albums` 和 `/api/songs` 的 `page` 参数不可用：任何值都返回 400
   `should be an integer`（字段名 `page`）。它们一次返回全量。
5. `/api/news`、`/api/search/album`、`/api/search/news` 用 `lastCid` 游标翻页，固定
   每页 10 条；`end=true` 时停止。`page` 参数在这几个接口上被忽略。
6. 搜索关键字必须非空；`+` 和 `?` 会触发服务端 500；空格行为不稳定，调用方最好先
   `strip()`。
7. `sourceUrl` 是带过期时间的签名 URL，`lyricUrl` 是静态 URL，`mvUrl` 目前恒为空。
   媒体内容不在 `monster-siren.hypergryph.com` 上，而在 `web.hycdn.cn` 与
   `res01.hycdn.cn`。
8. API 不返回 CORS 头，浏览器前端只能同源访问；第三方客户端用 HTTP 库直接请求即可。
9. 没有排序参数，所有列表顺序由服务端决定；分页游标语义依赖这个顺序，不要自行排序
   后再传 `lastCid`。
10. 资源不存在的错误码是 `104`，HTTP 状态仍是 200；参数错误是 HTTP 400 但 body 没有
    `code`，两类错误需要分开处理。

## 尚未确认

- `cate` 的完整语义，以及未来是否会出现新的取值。
- `type=1` / `type=3` 的实际样本；目前只有 bundle 里的枚举定义。
- 服务端限速策略：没有 `429` 或限速响应头，探测期间未触发限制。
- 中国大陆以外出口是否可用。
- `sourceUrl` 过期后的具体行为，以及 URL 的精确签发规则。
- 搜索的匹配实现（子串、分词、索引）与特殊字符的边界行为。
- 是否存在 bundle 未使用的隐藏接口。`page` 参数的校验残留暗示可能有，但当前不可用。

## 对客户端实现的含义

- 传输层用 `curl-cffi` 的 `AsyncSession`，默认 `impersonate="chrome"`，配置超时与重试；
  接口本身没有鉴权，不需要 cookie 管理。
- 返回值是 `TypedDict` 标注的原始 `dict`，保持字段原样，不做运行时校验。
- 错误分成业务错误（`code != 0`）、HTTP 参数错误、HTTP 响应错误与网络层错误；
  `104` 映射为 `NotFound`。
- news 与两类 search 用游标迭代器自动翻页，`end=false` 时继续请求。
- `sourceUrl` 是短时效字段，客户端方法名和文档提示"用前重新取"。
- 歌词接口只返回 URL；客户端另外提供 `get_lyrics()` 下载 `.lrc` 原文，不解析。
