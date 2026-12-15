# 官网数据源决策表 (SITE_SOURCES)

目标：拿到模型的**一手**发布信息。每个站点逐一检查了首页、博客/新闻页、更新日志、sitemap、RSS/Atom、页面自身加载的公开 JSON，选出最稳的方式。
检查日期：2026-12-15。机器可读配置在 `sources.json`；`python3 monitor.py --audit` 可以只读地列出各 html_links 源当前会记录什么。

## 通用机制（monitor.py）

- `html_links`：先把链接补全成绝对地址，**再去掉 ?query 和 #fragment，最后才套 link_regex**（之前 Kling 漏报就是 regex 先于去参数）。
- `sitemap` 字段：读 sitemap / sitemap index（支持 gz、`sitemap_follow_regex` 只跟指定子 sitemap），与页面抓取结果**取并集**（sitemap 会滞后，页面会漏旧文）。任一路失败只记警告，两路都失败才报错。
- 防刷屏（classify_unseen）：新出现但库里没有的 URL，若 lastmod 早于 14 天直接记基线；否则打开页面读 datePublished / article:published_time / <time>，3 天内才算新，更早记基线。lastmod 被站点批量重写（同一秒 ≥5 条）视为无信息；读不到页面则延后下一轮，不乱猜。`url_date_regex` 可从 URL 解析日期（DeepSeek）。
- `html_changelog`：没有 RSS 也没有稳定锚点的更新日志页，每个出现的日期是一条记录，新日期 = 新更新。
- 新增来源首次成功抓取自动记基线，不会把存量当新模型。
- 过滤：filters.py 的 STRICT_SOURCES（kling_blog、luma_news）要求标题像发布公告，SEO / how-to 文章不进巡检和展示页。

## 站点表

| 站点 | 选定方式 | 备用方式 | 已知缺口 |
|---|---|---|---|
| OpenAI | news/rss.xml（新鲜，到 12-14）+ ChatGPT release notes（html_changelog）+ HF/GitHub | openai.com/sitemap（仅 45 条，无 lastmod，未用） | developers.openai.com 的 API changelog 页面里取不到日期，rss.xml 最新只到 2026-05，没接入；API 侧变化靠新闻 RSS |
| Anthropic | news：sitemap(lastmod 不可信，要读页面日期) + 页面并集；Claude Platform 官方 release-notes feed.xml | anthropic_research 用第三方 Olshansk 镜像 RSS | 官方没有 RSS；镜像依赖第三方仓库；sitemap 的 lastmod 会被批量改写，所以必须读页面发布日期 |
| Google / DeepMind / Gemini | deepmind.google 的 sitemap（blog + models 页）+ 页面并集；blog.google 的 ai / gemini RSS；Gemini API changelog 与 Gemini Apps release notes（html_changelog） | developers / research 博客 RSS | deepmind 官方 RSS 已落后（最新到 09-30，而站点有 12-11 的文章）；Google 页面日期不全，部分模型页读不到发布日期 |
| xAI | x.ai/news（已跳转到 spacexsi.com）sitemap + 页面；docs.grok.com 的 release notes（html_changelog） | HF xai-org | 无 RSS（404）；域名迁移到 spacexsi.com，regex 两个域名都接受 |
| Meta AI | ai.meta.com/blog 页面抓取 | HF meta-llama / facebook、GitHub | sitemap 是 .gz 且返回 403；页面只列 10 篇且大量客户端渲染；ai.meta.com/blog/rss 不存在（会跳回首页）；about.fb.com/news/feed 有 RSS 但全是公司新闻，没接入 |
| Mistral | mistral.ai/news/rss（99 条，到 12-03）+ docs 的 release notes（html_changelog） | sitemap-index | 无 |
| DeepSeek | api-docs 的 sitemap（news/newsYYMMDD，从 URL 解析日期）+ updates 页面的 Date: 标题（html_headings） | HF deepseek-ai、GitHub | 没有 RSS；sitemap 无 lastmod |
| Qwen | **qwen.ai/research/rss**（官方新 feed，到 12-09）+ HF Qwen | 旧 qwenlm.github.io feed 已停在 2025-09，已停用 | 无 |
| Moonshot / Kimi | **kimi.com/en/blog**（K3、K3.1 Pro 等一手技术博客，页面抓取）+ platform.kimi.ai/blog（开发者博客） | HF moonshotai | platform 站 sitemap 里没有博客页；kimi.com sitemap 也没有博客页，只能靠页面 |
| MiniMax | minimax.io 的 **/news + /blog**（sitemap + 页面并集）+ platform.minimax.io 的 API release notes（html_changelog） | HF MiniMaxAI | 之前只抓 /news，漏了 /blog 下的 M4、H3 等模型文章；没有 RSS |
| Hugging Face | blog/feed.xml（937 条，到 12-14）+ models API（组织源 + 趋势榜） | daily_papers JSON（未接入） | 趋势榜会混入个人账号上传的模型 |
| Runway | sitemap + news / research 页面并集 | 无 RSS（404） | sitemap 的 lastmod 被统一改写，只能读页面日期；help center 更新日志返回 403；之前的 regex 只认两级路径，漏了 /news/<slug> 单级文章 |
| Black Forest Labs | bfl.ai sitemap（lastmod 可靠）+ 博客页 | HF black-forest-labs | 无 RSS；docs 站没有 changelog 页 |
| Luma | news sitemap + 页面；**changelog、models 页面（sitemap）** | 无 RSS | news 大量 SEO 文章（已用严格过滤）；changelog 页面无日期 |
| Kling | blog：sitemap-blog + 页面并集（正则先去参数）；release-note：sitemap-release | 无 RSS | **blog sitemap 滞后**（缺 4.5 Preview，最新只到 12-11），所以页面抓取不能去掉；release-note 页面是前端渲染，sitemap lastmod 只到 12-01；博客大量 SEO 文章 |
| Stability AI | news-updates?format=rss（最新 2026-08-25，与 sitemap 一致） | sitemap（news-updates 131 条） | 近期无新发布 |
| Pika | blog/feed.xml + sitemap 的 /model/ 页面 | 无 | 博客以 SEO 文章为主 |
| Z.ai (GLM) | HF zai-org + GitHub | docs.z.ai 的 release notes | 官网没有可抓的博客；docs 页面是前端渲染，没接入 |
| 字节 Seed / 腾讯混元 | HF bytedance / tencent + GitHub | 无 | 官网博客前端渲染、没有 RSS 和 sitemap，没接入 |
