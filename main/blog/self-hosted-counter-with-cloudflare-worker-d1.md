---
title: "从页脚访问量消失，到自建 Cloudflare Worker + D1 计数器"
canonical_url: "https://swhl.github.io/latest/blog/self-hosted-counter-with-cloudflare-worker-d1/"
markdown_url: "https://swhl.github.io/latest/blog/self-hosted-counter-with-cloudflare-worker-d1.md"
description: "某天发现博客页脚的「本站总访问量」和「访客数」空了。"
---

# 从页脚访问量消失，到自建 Cloudflare Worker + D1 计数器

> Canonical URL: https://swhl.github.io/latest/blog/self-hosted-counter-with-cloudflare-worker-d1/
> Markdown URL: https://swhl.github.io/latest/blog/self-hosted-counter-with-cloudflare-worker-d1.md

<!-- more -->

## 事情的开始

某天发现博客页脚的「本站总访问量」和「访客数」空了。

页面结构还在，两个 `<span>` 也还在，就是不填数字。这类问题最烦的地方在于：前端代码没动过，值却没了——你甚至不确定该从哪一层开始查。

## 一段不太光彩的排查过程

我第一反应是抓接口。脚本 `busuanzi.pure.mini.js` 能加载（HTTP 200），但真正返回数字的接口 `busuanzi.ibruce.info/busuanzi` 在我的命令行里一律 502 或超时。换了 Referer、换了 http/https、试了几个第三方镜像，全是失败。

于是我下了结论：**不蒜子官方服务挂了**。

这个结论听起来很合理——一个免费的第三方计数服务，说挂就挂，符合直觉。我甚至已经开始改代码，把脚本换成 Vercount（一个兼容不蒜子 span id 的替代品），并劝用户接受 "计数从 0 开始"。

直到用户说了一句：**"RapidOCR Docs 那个网站也用的这个，你看看那个还有数吗？"**

我查了。同样的脚本、同样的 span、同一个浏览器——那边数字好好地在那里。

我错了。

## 错在哪

问题出在我的网络环境，不在不蒜子。

我命令行的代理（`HTTP_PROXY=:52418`）和系统代理（`127.0.0.1:7897`）到 `ibruce.info` 都不通，但浏览器走的是另一条通道。我在命令行测出来的 502，只证明 "我的命令行访问不了这个域名"，不能证明 "这个服务挂了"。

这是个典型的错误：**把自己的网络问题，当成了服务端的故障**。

我把代码回退了，重新想这个问题。

## 真正的差异

既然接口活着、脚本一样、浏览器一样，两站唯一不同的就只剩一个变量：**域名**。

不蒜子是按 Referer 的 hostname 分域名存数据的：

| 站点 | 不蒜子服务端记录 |
|---|---|
| `rapidai.github.io` | 有数据，正常显示 |
| `swhl.github.io` | 空 |

代码一样、脚本一样，唯独这个域名的那条记录异常。服务端的事，前端改不出来。

旧数字也找不回来。我试过网页存档（2026-03, 2026-11 两个快照，页脚本来就是空的）、git 历史、本地缓存——数字只存在不蒜子服务端，没有任何副本。

## 选型：要一个靠谱的

不蒜子的根本问题不是偶尔 502，而是 **数据在别人服务器、按域名存、你看不到也导不出**。这次一个域名的数据莫名空了，你连排查的入口都没有。

所以我列了几条路：

| 方案 | 数据归属 | 补历史基数 | 成本 | 工作量 | 风险 |
|---|---|---|---|---|---|
| Vercount 托管 | 第三方 | 后台可改 | 免费 | 换一行 script | 中，仍是别人的服务 |
| GoatCounter / Umami | 第三方或自托管 | 可导入 | 免费 | 10 分钟 | 中，偏分析面板 |
| Vercount 自托管 | 自己 | 后台可改 | 免费额度内 | 半天 | 低 |
| **Cloudflare Worker + D1** | **自己，可导出备份** | **直接写初始值** | **免费额度足够** | **半天** | **最低** |

最终选了 Cloudflare Worker + D1。理由就一条：**数据在自己手里**。

D1 是 SQLite，能随时导出。服务挂了你能自己查、自己修，而不是对着一个空 span 发呆。至于历史基数——旧数找不回来了，那就设 0，从现在开始记。

博客是 GitHub Pages 托管的静态站，本来跑不了后端。Worker + D1 独立部署在 Cloudflare，页面只多一次跨域请求，两边互不干扰。

## 实现

三个组件：

| 组件 | 位置 | 职责 |
|---|---|---|
| 前端脚本 | `docs/javascripts/counter.js` | 生成访客 ID、发请求、填数字 |
| Worker | `counter/src/index.js` | 校验来源、哈希访客 ID、读写 D1 |
| D1 数据库 | Cloudflare 账号下 | 三张表存原始计数 |

一次访问的过程：

1. 前端生成两个 UUID：`vid` 存 `localStorage`（365 天），`view` 每次刷新新建
2. `POST /api`，带上 `vid`、`view`、当前路径
3. Worker 校验 `Origin` 白名单（只认自己的域名，挡外部刷量），把 `vid` 做 SHA-256 后写 D1：
   - `visitors` 表 `INSERT OR IGNORE` → 新访客才 UV +1
   - `views` 表 `INSERT OR IGNORE` → 新浏览才 PV +1（防重复提交）
   - `site_stats` 累加
4. 返回汇总值 + 当前页的 PV，前端填进原来的两个 span

几个设计点：

- **隐私**：只存 `vid` 的 SHA-256 摘要，不存原文，不记 IP / UA
- **历史基数**：`wrangler.toml` 里 `BASE_PV` / `BASE_UV` 两个环境变量，显示值 = 基数 + 实际计数
- **降级**：POST 失败退化为 GET 读取；再失败显示 `-`，不会白屏
- **版本归一化**：mike 多版本下 `/latest/blog/x/` 和 `/main/blog/x/` 视为同一篇

## 部署：关键代码

### 1. 建库与建表

```bash
npx wrangler d1 create swhl-counter          # 输出 database_id，填进 wrangler.toml
npx wrangler d1 execute swhl-counter --remote --file=counter/schema.sql
```

`schema.sql` 三张表：

```sql
CREATE TABLE site_stats (id INTEGER PRIMARY KEY, pv INTEGER DEFAULT 0, uv INTEGER DEFAULT 0);
INSERT OR IGNORE INTO site_stats VALUES (1, 0, 0);

CREATE TABLE visitors (vid TEXT PRIMARY KEY, first_seen TEXT DEFAULT (datetime('now')));

CREATE TABLE views (
  view_id TEXT PRIMARY KEY,
  vid TEXT NOT NULL,
  path TEXT NOT NULL,
  created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_views_vid ON views(vid);
CREATE INDEX IF NOT EXISTS idx_views_created ON views(created_at);
```

### 2. Worker 绑定配置

`counter/wrangler.toml`：

```toml
name = "swhl-counter"
main = "src/index.js"
compatibility_date = "2026-12-14"

[vars]
BASE_PV = "0"          # 历史基数，不知道就留 0
BASE_UV = "0"

[[d1_databases]]
binding = "DB"         # Worker 里用 env.DB 访问
database_name = "swhl-counter"
database_id = "34bbf14c-..."   # 上一步 create 输出的 ID
```

### 3. Worker 写入逻辑（关键）

`counter/src/index.js`：

```js
const digest = await sha256(vid);

// 访客去重：新访客才给 UV +1
const uvRes = await env.DB.prepare(
  "INSERT OR IGNORE INTO visitors (vid) VALUES (?)"
).bind(digest).run();
const isNewVisitor = (uvRes.meta && uvRes.meta.changes) > 0;

// 浏览去重：同一 view 重复提交不计数
const pvRes = await env.DB.prepare(
  "INSERT OR IGNORE INTO views (view_id, vid, path) VALUES (?, ?, ?)"
).bind(view, digest, pagePath).run();

if ((pvRes.meta && pvRes.meta.changes) > 0) {
  await env.DB.prepare(
    "UPDATE site_stats SET pv = pv + 1, uv = uv + ? WHERE id = 1"
  ).bind(isNewVisitor ? 1 : 0).run();
}
```

### 4. 前端接入

`docs/javascripts/counter.js` —— API 地址指向部署后的 Worker 域名：

```js
var API = "https://swhl-counter.swhl.workers.dev/api";
var payload = { vid: getVisitorId(), view: uuid(), path: location.pathname };
```

`overrides/partials/footer.html` —— 沿用原来的两个 span，只换脚本：

```html
<script defer src="{{ 'javascripts/counter.js' | url }}"></script>
本站总访问量：<span id="busuanzi_value_site_pv"></span> 次
访客数：<span id="busuanzi_value_site_uv"></span> 人
```

### 5. 部署与验证

```bash
npx wrangler deploy --config counter/wrangler.toml    # 部署 Worker
curl https://swhl-counter.swhl.workers.dev/api        # 应返回 {"pv":0,"uv":0}
```

前端 push 到 main，GitHub Actions 自动构建部署。文章阅读数由 `hooks/page_views.py` 在构建时注入：博客文章进左侧「元数据」，普通文章放到文末事实栏首位。

## 部署踩的坑

### 1. workers.dev 子域名

`wrangler deploy` 卡在子域名注册，要求去网页确认。网页打开一看是 **买域名** 的页面，要 $8.20/ 年。

不需要买。直接用 Cloudflare 账户 API 免费注册：

```bash
curl -X PUT -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subdomain":"swhl"}' \
  "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/workers/subdomain"
```

`swhl.workers.dev` 到手，没花钱。

### 2. D1 的 `changes()` 不是函数

部署后 POST 一律 500，报 `TypeError: uvRes.changes is not a function`。

D1 的 `run()` 返回值上，变更行数在 `meta.changes`，不是 `changes()` 方法。改成：

```js
const isNewVisitor = (uvRes.meta && uvRes.meta.changes) > 0;
```

诡异的是改完重新部署，错误依旧——本地代理把 500 响应缓存了。加上 `Cache-Control: no-cache` 的请求头才看到新版本的行为。

这个问题藏得深：`visitors` 表在写入（因为 INSERT 本身成功），但 `views` 和汇总永远是 0。光看 "有没有数据" 会误判成 "部分功能正常"。

### 3. hook 没注册 / 路径取错

文章阅读数是后加的需求，用 MkDocs hook 在文章页注入元素。连踩两个坑：

- 创建了 `hooks/page_views.py`，忘了在 `mkdocs.yml` 的 `hooks:` 列表里注册——构建时根本不执行
- 注册后仍不生效：用了 `page.src_uri`，但 MkDocs 里路径挂在 `page.file.src_uri` 上

第二个坑尤其隐蔽。我最初的单测用 `SimpleNamespace(src_uri=...)` 构造假 page，恰好和错误的写法对上了，于是单测全绿、线上全空。后来用 **真实 MkDocs 构建** 验证才暴露出来。

教训：**测试要用真实对象，不要自己造一个刚好能通过的对象**。

## 额度

顺手查了 D1 免费额度，比我原先以为的宽松：

| 项 | 免费版 |
|---|---|
| 单库存储 | 500 MB（约 150–200 万条浏览记录） |
| 每日读取 | 500 万行 |
| 每日写入 | 10 万行 |
| PV 数字上限 | SQLite INTEGER，9.2×10¹⁸ |

个人博客基本用不完。真到快满的时候，清旧 `views` 记录即可，汇总值不受影响。

## 优缺点

换这套之后：

**好处**——数据自主、可导出备份；能扩展出文章级阅读数和热门排行；去重逻辑自己掌控；访客 ID 只存哈希。

**代价**——多一套要维护的东西；`.workers.dev` 国内访问速度看网络（慢的话绑自有域名走 CDN）；UV 仍是前端计数的通病（清缓存、无痕、换设备都算新访客）；防刷只做到 Origin 白名单这一层。

## 最后

这次绕的弯路，本质是同一个错误的两面：**用自己环境的现象代替对服务本身的判断**。命令行访问不通，就断言服务挂了；单测对象造得不对，就断言代码没问题。

一个免费的第三方服务，数据不在你手里，出问题时你连 "它到底是不是挂了" 都判断不了。从这个角度说，换成自建方案的意义不只是计数更准，而是 **你能看清楚发生了什么**。

现在页脚数字在涨，博客文章左侧「元数据」里也多了一个眼睛图标和 "阅读数"，普通文章则放在文末事实栏首位。旧数字回不来，从今天开始记就是了。

