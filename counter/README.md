# SWHL 计数器部署说明

自建计数：Cloudflare Worker + D1。站点 PV/UV + 单篇文章阅读数。数据在自己账号下，可导出。

## 已部署状态（2026-12-14）

| 项 | 值 |
|---|---|
| 账号 | liekkaskono@163.com |
| D1 数据库 | `swhl-counter`，ID `34bbf14c-86e9-4b47-b3f6-69c6d411fe5d` |
| Worker 域名 | `https://swhl-counter.swhl.workers.dev` |
| workers.dev 子域 | `swhl`（免费） |
| 历史基数 | `BASE_PV=0` / `BASE_UV=0` |

## 架构

| 文件 | 作用 |
|---|---|
| `counter/src/index.js` | Worker：`/api` 站点计数、`/api/page?path=` 单页计数、CORS, SHA-256 去重 |
| `counter/schema.sql` | D1 三张表：`site_stats` / `visitors` / `views` |
| `counter/wrangler.toml` | Worker 配置 + 历史基数 + D1 绑定 |
| `docs/javascripts/counter.js` | 前端：生成访客 ID、上报、填 span |
| `hooks/page_views.py` | 文章页标题下注入 `#page-view-count` |
| `overrides/partials/footer.html` | 页脚引入 counter.js（保留原 span id） |

## 接口

```text
GET  /api                     → {pv, uv}              站点总计数
GET  /api/page?path=/blog/x   → {pv, uv, path}        单页计数
POST /api  {vid, view, path}  → {pv, uv, page:{...}}   上报 + 返回两者
```

路径归一化：`/latest/blog/x/` 与 `/main/blog/x/` 统一为 `/blog/x`，多版本共享计数。

## 运维命令

```bash
# 改基数后重新部署
npx wrangler deploy --config counter/wrangler.toml

# 查线上数据
npx wrangler d1 execute swhl-counter --remote --command="SELECT * FROM site_stats" --json
npx wrangler d1 execute swhl-counter --remote --command="SELECT path, COUNT(*) n FROM views GROUP BY path ORDER BY n DESC LIMIT 10" --json

# 导出备份
npx wrangler d1 export swhl-counter --remote --output=counter-backup.sql
```

## 隐私

- 访客 ID 是前端 localStorage 的随机 UUID；服务端只存 SHA-256 摘要
- 不记录 IP / User-Agent
- 清 localStorage 或换设备 = 新访客（UV 的前端计数通病）
