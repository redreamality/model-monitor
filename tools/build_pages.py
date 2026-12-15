#!/usr/bin/env python3
"""Build the single-language showcase pages from site/page.html + site/body_*.html + site/style.css.

  docs/index.html, docs/cn/index.html, docs/ja/index.html        home (en default like redreamality.com, zh, ja)
  docs/<lang>/{discoveries,channels,noise,releases,how}/index.html  inner pages, same structure in every language

Every visible string, aria label and generated sentence comes from the language's own table
below, so no page mixes languages. All three pages read the same ../data.json. Run after
editing the template or the strings:  python3 tools/build_pages.py
deploy_showcase.py does not touch these files (it only commits docs/data.json + docs/sitemap.xml).
"""
import json, re, sys
from pathlib import Path
from page_strings import PSTR, JS2

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://redreamality.com"
MON = "/model-monitor/"
LANGS = {  # lang -> (output dir under docs/, html lang, main-site prefix, og locale, page path)
    "en": ("", "en", "", "en_US", MON),
    "zh": ("cn/", "zh-CN", "/cn", "zh_CN", MON + "cn/"),
    "ja": ("ja/", "ja", "/ja", "ja_JP", MON + "ja/"),
}
# (path under the language dir, body template, title key, description key, subnav label key)
PAGES = [("", "home", "title", "desc", "sub_home"),
         ("discoveries/", "discoveries", "t_disc", "d_disc", "e1h"),
         ("channels/", "channels", "t_chan", "d_chan", "e2h"),
         ("noise/", "noise", "t_noise", "d_noise", "e3h"),
         ("releases/", "releases", "t_rel", "d_rel", "e4h"),
         ("how/", "how", "t_how", "d_how", "e5h")]
SWITCH = [("en", "🇺🇸", "English"), ("zh", "🇨🇳", "中文"), ("ja", "🇯🇵", "日本語")]

# Only the English default page is reachable from the main site's /cn/ and /ja/ menus (they all link
# /model-monitor/). Send same-site visitors coming from /cn/... or /ja/... to their language page.
# Only the main site's own prefixes count, never /model-monitor/cn|ja/, so switching back to English never loops.
REDIRECT = """<script>
(function () {
  try {
    if (!document.referrer) return;
    var r = new URL(document.referrer);
    if (r.origin !== location.origin) return;
    var m = /^\\/(cn|ja)(\\/|$)/.exec(r.pathname);
    if (m) location.replace('/model-monitor/' + m[1] + '/' + location.hash);
  } catch (e) {}
})();
</script>
"""

STR = {
"en": dict(
  title="Model Monitor — AI New-Model Radar: What Official Pages Don't Show | Redreamality",
  og_title="Model Monitor — AI New-Model Radar",
  desc="An always-on monitor for new AI models. Beyond listing releases, it shows what official pages leave out: when each release actually surfaced, which Hugging Face repos were created long before going public, which official channels lag, and how much noise was filtered out.",
  nav_aria="Main", open_menu="Open main menu", theme_aria="Toggle dark mode", theme_title="Switch between dark and light mode", lang_aria="Language",
  nav_home="Home", nav_garden="Garden", nav_blog="Blog", nav_chaos="Chaos (News)", nav_talks="Talks", nav_questions="Questions",
  nav_notes="Notes", nav_meditations="Meditations", nav_visuals="Visuals", nav_projects="Projects", nav_all_projects="All projects",
  nav_monitor="Model Monitor", nav_about="About",
  kicker="LIVE · AI new-model radar", h1="Model <span>Monitor</span>",
  lead="Labs' own pages only tell you what shipped. This always-on monitor records what they leave out: <b>when we first saw each release</b>, <b>which Hugging Face models were created long before going public</b>, <b>which official channels lag or miss posts</b>, and <b>how much noise was filtered out to keep the list clean</b>.",
  st1="Caught live", st2="Release → seen", st3="Created first, public later", st4="Noise filtered",
  toc_aria="On this page", toc1="Discovery log", toc2="Channel audit", toc3="Noise ledger", toc4="Last 60 days", toc5="How it works",
  err="Live data (<code>data.json</code>) failed to load, so only the static page is shown.",
  disc_h2="Discovery log", disc_small="When we saw it",
  disc_sub="Only items <b>caught live</b> after the monitor went online are listed (the initial backlog does not count). Each row compares the time the source gives with the time we first saw it. <span class=\"tag hf_hidden\">Public later</span> means the Hugging Face creation time is far earlier than the first time the repo appeared in the org's public list. HF pages show only created and updated times, never the day a repo went public (usually it was private first; occasionally it was renamed or transferred). <span class=\"tag trending\">Entered trending</span> records when a model entered the trending list; the list itself shows only the current ranking, not when a model got there.",
  dtabs_aria="Filter by type", loading="Loading…",
  ch_h2="Channel audit", ch_small="Where first-hand news comes from",
  ch_sub="For every site we checked the homepage, blog, changelog, sitemap and RSS one by one. Below are the chosen fetch methods and known gaps (translated from <code>SITE_SOURCES.md</code> in the repo). The date after an RSS or changelog channel is <b>the publish date of its newest entry</b>, so you can see at a glance which official feed has gone quiet: channels with no new entry for more than 45 days are marked orange. Most items from page and sitemap scrapes carry no date, and Hugging Face and GitHub dates reflect release cadence rather than channel health, so those channels show no date.",
  rest="Other org and repo sources",
  noise_h2="Noise ledger", noise_small="Why the list stays clean",
  noise_note="Quantized conversions such as GGUF, AWQ, GPTQ, MLX and FP8 are dropped at fetch time and never stored, so they are not counted above. Filtered items do not appear in any list on this page.",
  sig_h2="Releases, last 60 days", sig_small="Filtered and merged",
  sig_sub="Sorted by the publish time the source gives. “+N variants” means different sizes or versions of the same model were merged into one row; “also in” means the same release also appeared on other channels. ",
  tabs_aria="Filter by category", search_ph="Search titles or sources…", search_aria="Search",
  how_h2="How it works", how_sub="Code does the watching; the bot checks that the code is still watching.",
  s1h="Always-on collection", s1p="A long-running Python process polls RSS, official pages and sitemaps, changelogs, the Hugging Face API and GitHub every 15 minutes. The <code>sources.json</code> config hot-reloads, and one failing source never blocks the others.",
  s2h="SQLite dedup", s2p="Each entry is stored once per source and link. A newly added source's first fetch is recorded as backlog; only entries that appear later count as new, together with the time we first saw them.",
  s3h="Filtering at read time", s3p="Noise filtering and variant merging happen at read time, so the rules can change at any time without losing history. This page and the patrol reports use the same rules.",
  s4h="Bot patrol", s4p="Every 6 hours the bot checks the long-running process and the health of every source, then reports genuinely new models and anomalies. News from up-and-coming labs is added separately from X.",
  snapshot="Model Monitor · snapshot", source_code="Source on GitHub",
  copyright="© <span id=\"year\">2026</span>. All Rights Reserved.", privacy="Privacy", sitemap="Sitemap", rss="RSS Feed",
),
"zh": dict(
  title="模型监控 — AI 新模型雷达：官网之外的增量信息 | Redreamality",
  og_title="模型监控 — AI 新模型雷达",
  desc="AI 新模型常驻监控：不只列出发布，还给出官网看不到的部分——我们几点看到、Hugging Face 上哪些模型先建仓后公开、各官网渠道哪里滞后、过滤掉了多少噪音。",
  nav_aria="主导航", open_menu="打开主菜单", theme_aria="切换深色模式", theme_title="切换深色 / 浅色模式", lang_aria="语言",
  nav_home="首页", nav_garden="花园", nav_blog="博客", nav_chaos="底噪 (News)", nav_talks="演讲", nav_questions="思考问题",
  nav_notes="阅读笔记", nav_meditations="沉思录", nav_visuals="可视化", nav_projects="项目", nav_all_projects="全部项目",
  nav_monitor="模型监控", nav_about="关于",
  kicker="实时 · AI 新模型雷达", h1="模型<span>监控</span>",
  lead="各家官网只告诉你「发布了什么」。这个常驻监控记下的是它们不告诉你的：<b>我们几点看到</b>、<b>Hugging Face 上哪些模型先建仓、很久之后才公开</b>、<b>哪些官方渠道滞后或漏发</b>，以及<b>为了列表干净过滤掉了多少噪音</b>。",
  st1="实时捕获", st2="发布 → 捕获", st3="先建仓后公开", st4="噪音已过滤",
  toc_aria="页面目录", toc1="发现记录", toc2="渠道体检", toc3="降噪账本", toc4="近 60 天发布", toc5="工作方式",
  err="实时数据（<code>data.json</code>）加载失败，只显示静态页面。",
  disc_h2="发现记录", disc_small="我们何时看到",
  disc_sub="只收监控上线后<b>实时捕获</b>的条目（建库时的存量不算），每条都对比来源给出的时间和我们第一次看到它的时间。<span class=\"tag hf_hidden\">先建后公开</span> 指 Hugging Face 上的创建时间远早于它第一次出现在组织公开列表里的时间，HF 页面只显示创建和更新时间，不显示它哪天才公开（通常是先私有、后公开，少数是改名或转移）。<span class=\"tag trending\">趋势入榜</span> 记录模型进入趋势榜的时间；趋势榜本身只显示当前排名，不显示什么时候上的榜。",
  dtabs_aria="按类型筛选", loading="加载中…",
  ch_h2="渠道体检", ch_small="一手信息从哪来",
  ch_sub="每个站点都逐一查过首页、博客、更新日志、sitemap 和 RSS，下面是选定的抓取方式和已知缺口（来自仓库里的 <code>SITE_SOURCES.md</code>）。RSS 和更新日志渠道后面的日期是<b>该渠道里最新一条的发布日期</b>，可以直接看出哪个官方订阅源已经停更：超过 45 天没有新条目的标成橙色。页面和 sitemap 抓取的存量大多没有日期，Hugging Face 和 GitHub 的日期反映的是发布节奏而不是渠道好坏，所以这几类不标日期。",
  rest="其余组织与仓库源",
  noise_h2="降噪账本", noise_small="列表为什么干净",
  noise_note="GGUF、AWQ、GPTQ、MLX、FP8 等量化转制在抓取时就丢弃了，不入库，所以没算在上面的数字里。被过滤的条目不会出现在本页任何列表中。",
  sig_h2="近 60 天发布", sig_small="已过滤、已合并",
  sig_sub="按来源给出的发布时间排列。「+N 个变体」表示同一模型的不同尺寸或版本合并成了一条；「也见于」表示同一条发布在其他渠道也出现过。",
  tabs_aria="按类别筛选", search_ph="搜索标题或来源…", search_aria="搜索",
  how_h2="工作方式", how_sub="代码负责盯，机器人负责检查代码有没有在盯。",
  s1h="常驻采集", s1p="Python 常驻进程每 15 分钟轮询 RSS、官网页面与 sitemap、更新日志、Hugging Face API 和 GitHub，配置 <code>sources.json</code> 热加载，单个源失败不影响其他源。",
  s2h="SQLite 去重", s2p="每条按来源和链接只存一次。新接入的源第一次抓取全部记为存量，之后出现的才算新条目，并记下首次看到的时间。",
  s3h="读时过滤", s3p="噪音过滤和变体合并在读取时做，规则可以随时改而不丢历史。本页、巡检报告用的是同一套规则。",
  s4h="机器人巡检", s4p="机器人每 6 小时检查常驻进程和各源健康，汇报真正的新模型和异常；新锐实验室的动态另外从 X 上补充。",
  snapshot="模型监控 · 快照", source_code="GitHub 源码",
  copyright="© <span id=\"year\">2026</span>. 保留所有权利。", privacy="隐私", sitemap="网站地图", rss="RSS 订阅",
),
"ja": dict(
  title="モデルモニター — AI 新モデルレーダー：公式サイトでは見えない情報 | Redreamality",
  og_title="モデルモニター — AI 新モデルレーダー",
  desc="AI の新モデルを常時監視。発表を並べるだけでなく、公式ページに載らない情報も示します：いつ検出したか、Hugging Face でどのリポジトリが作成から大きく遅れて公開されたか、どの公式チャネルが遅れているか、どれだけのノイズを除去したか。",
  nav_aria="メインナビゲーション", open_menu="メインメニューを開く", theme_aria="ダークモードの切り替え", theme_title="ダーク / ライトモードを切り替え", lang_aria="言語",
  nav_home="ホーム", nav_garden="ガーデン", nav_blog="ブログ", nav_chaos="カオス (News)", nav_talks="プレゼンテーション", nav_questions="考察",
  nav_notes="読書ノート", nav_meditations="瞑想録", nav_visuals="ビジュアル", nav_projects="プロジェクト", nav_all_projects="すべてのプロジェクト",
  nav_monitor="モデルモニター", nav_about="私について",
  kicker="ライブ · AI 新モデルレーダー", h1="モデル<span>モニター</span>",
  lead="各社の公式ページが伝えるのは「何を発表したか」だけです。この常駐モニターは、そこに載らないことを記録します：<b>私たちがいつ見つけたか</b>、<b>Hugging Face でどのモデルが作成からずっと後になって公開されたか</b>、<b>どの公式チャネルが遅れたり取りこぼしたりしているか</b>、そして<b>一覧をきれいに保つためにどれだけのノイズを除去したか</b>。",
  st1="リアルタイム検出", st2="発表 → 検出", st3="作成後に遅れて公開", st4="除去したノイズ",
  toc_aria="ページ目次", toc1="検出記録", toc2="チャネル点検", toc3="ノイズ台帳", toc4="直近 60 日", toc5="仕組み",
  err="リアルタイムデータ（<code>data.json</code>）の読み込みに失敗したため、静的ページのみ表示しています。",
  disc_h2="検出記録", disc_small="いつ見つけたか",
  disc_sub="モニター稼働後に<b>リアルタイムで検出</b>した項目だけを載せています（初回取り込み時の既存分は含みません）。各行で、ソースが示す時刻と私たちが初めて見た時刻を比べています。<span class=\"tag hf_hidden\">遅れて公開</span> は、Hugging Face 上の作成時刻が、組織の公開一覧に初めて現れた時刻よりずっと早いことを示します。HF のページには作成日時と更新日時しかなく、いつ公開されたかは表示されません（多くは非公開で作成してから公開、まれに改名や移管）。<span class=\"tag trending\">トレンド入り</span> はモデルがトレンドに入った時刻の記録です。トレンド自体は現在の順位しか示さず、いつ入ったかは分かりません。",
  dtabs_aria="種類で絞り込み", loading="読み込み中…",
  ch_h2="チャネル点検", ch_small="一次情報の出どころ",
  ch_sub="サイトごとにトップページ、ブログ、更新履歴、sitemap、RSS を一つずつ確認しました。以下は採用した取得方法と既知の欠落です（リポジトリの <code>SITE_SOURCES.md</code> を翻訳）。RSS と更新履歴のチャネルの後ろの日付は<b>そのチャネルの最新項目の公開日</b>で、どの公式フィードが更新停止しているか一目で分かります。45 日以上新しい項目がないものはオレンジ色で示します。ページや sitemap の取得分は大半が日付なしで、Hugging Face と GitHub の日付はチャネルの良し悪しではなく発表のペースを反映するため、これらには日付を付けていません。",
  rest="その他の組織・リポジトリのソース",
  noise_h2="ノイズ台帳", noise_small="一覧がきれいな理由",
  noise_note="GGUF、AWQ、GPTQ、MLX、FP8 などの量子化変換は取得時点で破棄して保存しないため、上の数字には含まれません。除外した項目はこのページのどの一覧にも表示されません。",
  sig_h2="直近 60 日の発表", sig_small="フィルタ・統合済み",
  sig_sub="ソースが示す公開時刻の順に並べています。「+N 件の派生」は同じモデルの異なるサイズやバージョンを 1 行にまとめたもの、「他の掲載先」は同じ発表が他のチャネルにも出たことを示します。",
  tabs_aria="カテゴリで絞り込み", search_ph="タイトルやソースを検索…", search_aria="検索",
  how_h2="仕組み", how_sub="見張るのはコード。コードがちゃんと見張っているかを確かめるのはボット。",
  s1h="常駐収集", s1p="Python の常駐プロセスが 15 分ごとに RSS、公式ページと sitemap、更新履歴、Hugging Face API、GitHub を巡回します。設定ファイル <code>sources.json</code> はホットリロードされ、1 つのソースが失敗しても他には影響しません。",
  s2h="SQLite で重複排除", s2p="各項目はソースとリンクごとに 1 回だけ保存します。新しく追加したソースの初回取得分はすべて既存分として扱い、その後に現れたものだけを新着として、初めて見た時刻とともに記録します。",
  s3h="読み出し時にフィルタ", s3p="ノイズ除去と派生の統合は読み出し時に行うため、履歴を失わずにいつでもルールを変えられます。このページと巡回レポートは同じルールを使っています。",
  s4h="ボットの巡回", s4p="ボットが 6 時間ごとに常駐プロセスと各ソースの状態を確認し、本当に新しいモデルと異常を報告します。新興ラボの動向は別途 X から補います。",
  snapshot="モデルモニター · スナップショット", source_code="GitHub のソース",
  copyright="© <span id=\"year\">2026</span>. 無断転載を禁じます。", privacy="プライバシー", sitemap="サイトマップ", rss="RSS フィード",
),
}

# Strings built at run time from data.json. Source names and channel kinds are translated here;
# model titles stay in their original language.
JS = {
"en": r'''var T = {
    lang:"en", useRaw:false, trending:"Trending · ",
    min:function(n){return n+" min";}, hr:function(n){return n+" h";}, day:function(n){return n+(n===1?" day":" days");},
    all:"All",
    type:{official:"Official", hf_hidden:"Public later", hf_new:"New HF repo", trending:"Entered trending", release:"GitHub release", repo:"New repo"},
    tab:{llm:"LLM", media:"Video & Image", hf:"Hugging Face", github:"GitHub"},
    via:{rss:"RSS", sitemap_page:"sitemap + page", page:"page scrape", changelog:"changelog", headings:"updates page", hf_org:"HF org", hf_trending:"HF trending", gh_releases:"GitHub Releases", gh_new_repos:"GitHub new repos", gh_search:"GitHub search"},
    noise:{blog:"Marketing / tutorial / SEO posts", derivative:"LoRA / merges / conversions / uncensored fine-tunes", tooling:"SDK / demo / docs repos", prerelease:"nightly / alpha / beta / rc pre-releases", nav:"Section headers / empty titles"},
    src:{},
    liveUnit:"", liveLabel:"New items caught live", liveHint:function(s){return "Since monitoring began on "+s+"; deduplicated and denoised";},
    lagLabel:"Official release → we saw it", lagHint:function(n){return "Median over "+n+" releases with exact timestamps";},
    hiddenUnit:"", hiddenLabel:"HF repos created first, public later", hiddenHint:"Created 2+ hours before they went public",
    noiseLabel:"Noise filtered", noiseHint:function(d,m){return "Items fetched in the last "+d+" days; another "+m+" merged as variants";},
    srcOk:function(a,b){return a+"/"+b+" sources healthy";}, every:function(m){return "Polled every "+m+" min";},
    lastPoll:function(t){return "Last poll "+t+" (local time)";}, total:function(n){return n.toLocaleString("en")+" items stored";},
    noPub:"the source gives no publish time", dateOnly:function(d){return "the official post is dated "+d+" only";},
    official:function(t,du){return [["published "+t+", "],["caught "+du+" later",1]];},
    hidden:function(d,du){return [["repo created "+d+", "],["listed publicly "+du+" later",1]];},
    hfNew:function(t,du){return [["repo created "+t+", "],["caught "+du+" later",1]];},
    trend:function(du,d){return [["entered trending "],[du+" after upload",1],[" (created "+d+")"]];},
    repo:function(d,t){return "repo created "+d+", first listed "+t;},
    release:function(t,du){return [["released "+t+", "],["caught "+du+" later",1]];},
    emptyDisc:"Nothing of this type has been caught live yet.", seenTitle:"First seen (local time)",
    variants:function(n){return "+"+n+(n===1?" variant":" variants");}, showAll:function(n){return "Show all "+n;},
    chanOk:function(a,b){return a+"/"+b+" channels healthy";}, method:"Chosen method", gap:"Known gaps",
    newest:function(d){return "latest "+d;}, stale:" · stalled",
    pending:"Translation pending: the channel notes changed recently and have not been translated yet.",
    noiseSub:function(d,r){return "Over the last "+d+" days, all channels produced "+r+" dated items. Lab blogs are full of marketing, tutorial and SEO posts, Hugging Face is crowded with LoRAs and conversions, and the same model shows up again and again in different sizes and on different channels. Here is how much each step removed.";},
    flow:["Raw items","Removed by rules","Merged as variants / same release","Releases kept"],
    emptyFeed:"No matching items.", also:" · also in ", sep:", ",
    dnote:function(s){return "All times are in your local time zone. Lags include our own misses: Kling 4.5 Preview, for example, was caught 14 hours late because the blog sitemap lagged and a page rule had a bug at the time (both fixed). Official posts that carry only a date cannot give an hour-level lag. Monitoring started on "+s+", so the sample is still small and the numbers will settle over time.";},
    asof:function(t){return "Last poll "+t+" (local time).";},
    unavailable:"Live data is temporarily unavailable."
  };''',
"zh": r'''var T = {
    lang:"zh", useRaw:true, trending:"趋势榜 · ",
    min:function(n){return n+" 分钟";}, hr:function(n){return n+" 小时";}, day:function(n){return n+" 天";},
    all:"全部",
    type:{official:"官方公告", hf_hidden:"先建后公开", hf_new:"HF 新仓库", trending:"趋势入榜", release:"GitHub 发布", repo:"新仓库"},
    tab:{llm:"大语言模型", media:"视频 / 图像", hf:"Hugging Face", github:"GitHub"},
    via:{rss:"RSS", sitemap_page:"sitemap + 页面", page:"页面抓取", changelog:"更新日志", headings:"更新页", hf_org:"HF 组织", hf_trending:"HF 趋势榜", gh_releases:"GitHub 发布页", gh_new_repos:"GitHub 新仓库", gh_search:"GitHub 搜索"},
    noise:{blog:"营销 / 教程 / SEO 文章", derivative:"LoRA / 合并 / 转制 / 去审查微调", tooling:"SDK / 演示 / 文档类仓库", prerelease:"nightly / alpha / beta / rc 预发布", nav:"栏目标题 / 空标题"},
    src:{SRC_ZH},
    liveUnit:"条", liveLabel:"实时捕获的新条目", liveHint:function(s){return "自 "+s+" 监控上线起，已去重去噪";},
    lagLabel:"官方发布 → 我们看到", lagHint:function(n){return "中位数，样本 "+n+" 条带精确时间的发布";},
    hiddenUnit:"个", hiddenLabel:"HF 先建仓、后公开", hiddenHint:"创建时间早于公开时间 2 小时以上",
    noiseLabel:"噪音已过滤", noiseHint:function(d,m){return "近 "+d+" 天抓到的条目，另合并变体 "+m+" 条";},
    srcOk:function(a,b){return a+"/"+b+" 个源正常";}, every:function(m){return "每 "+m+" 分钟轮询";},
    lastPoll:function(t){return "上次轮询 "+t+"（本地时间）";}, total:function(n){return "累计入库 "+n.toLocaleString("zh-CN")+" 条";},
    noPub:"来源没有给出发布时间", dateOnly:function(d){return "官方只标了日期 "+d;},
    official:function(t,du){return [["官方 "+t+" 发布，"],[du+"后",1],["捕获"]];},
    hidden:function(d,du){return [["仓库 "+d+" 创建，"],[du+"后",1],["才出现在公开列表"]];},
    hfNew:function(t,du){return [["仓库 "+t+" 创建，"],[du+"后",1],["捕获"]];},
    trend:function(du,d){return [["上传 "+du+"后",1],["进入趋势榜（创建于 "+d+"）"]];},
    repo:function(d,t){return "仓库创建于 "+d+"，"+t+" 首次出现在列表";},
    release:function(t,du){return [["发布于 "+t+"，"],[du+"后",1],["捕获"]];},
    emptyDisc:"这一类暂时没有实时捕获的条目。", seenTitle:"首次看到（本地时间）",
    variants:function(n){return "+"+n+" 个变体";}, showAll:function(n){return "显示全部 "+n+" 条";},
    chanOk:function(a,b){return a+"/"+b+" 渠道正常";}, method:"选定方式", gap:"已知缺口",
    newest:function(d){return "最新 "+d;}, stale:" · 停滞",
    pending:"",
    noiseSub:function(d,r){return "近 "+d+" 天，各渠道共抓到 "+r+" 条带日期的条目。官网博客里混着大量营销、教程和 SEO 文章，Hugging Face 上满是 LoRA 和二次转制，同一个模型还会以不同尺寸、在不同渠道反复出现。下面是每一步去掉了多少。";},
    flow:["原始条目","规则过滤","合并为变体 / 同一发布","留下的发布"],
    emptyFeed:"没有符合条件的条目。", also:" · 也见于 ", sep:"、",
    dnote:function(s){return "时间都按你的本地时区显示。时差包括我们自己的漏抓：例如 Kling 4.5 Preview 晚了 14 小时，是因为当时博客 sitemap 滞后、页面规则又有缺陷，已修复。只标日期的官方文章无法算出小时级时差。监控从 "+s+" 开始，样本还少，数字会随时间变稳。";},
    asof:function(t){return "上次轮询 "+t+"（本地时间）。";},
    unavailable:"实时数据暂时不可用。"
  };''',
"ja": r'''var T = {
    lang:"ja", useRaw:false, trending:"トレンド · ",
    min:function(n){return n+" 分";}, hr:function(n){return n+" 時間";}, day:function(n){return n+" 日";},
    all:"すべて",
    type:{official:"公式発表", hf_hidden:"遅れて公開", hf_new:"HF 新規リポジトリ", trending:"トレンド入り", release:"GitHub リリース", repo:"新規リポジトリ"},
    tab:{llm:"大規模言語モデル", media:"動画 / 画像", hf:"Hugging Face", github:"GitHub"},
    via:{rss:"RSS", sitemap_page:"sitemap + ページ", page:"ページ取得", changelog:"更新履歴", headings:"更新ページ", hf_org:"HF 組織", hf_trending:"HF トレンド", gh_releases:"GitHub リリース", gh_new_repos:"GitHub 新規リポジトリ", gh_search:"GitHub 検索"},
    noise:{blog:"マーケティング / チュートリアル / SEO 記事", derivative:"LoRA / マージ / 変換 / 検閲解除ファインチューン", tooling:"SDK / デモ / ドキュメント系リポジトリ", prerelease:"nightly / alpha / beta / rc プレリリース", nav:"セクション見出し / 空のタイトル"},
    src:{SRC_JA},
    liveUnit:"件", liveLabel:"リアルタイムで検出した新着", liveHint:function(s){return s+" の監視開始以降、重複とノイズを除去済み";},
    lagLabel:"公式発表 → 私たちが検出", lagHint:function(n){return "中央値、正確な時刻付きの発表 "+n+" 件";},
    hiddenUnit:"件", hiddenLabel:"HF で作成後、遅れて公開", hiddenHint:"作成から公開まで 2 時間以上",
    noiseLabel:"除去したノイズ", noiseHint:function(d,m){return "直近 "+d+" 日間に取得した項目。ほかに "+m+" 件を派生として統合";},
    srcOk:function(a,b){return a+"/"+b+" ソースが正常";}, every:function(m){return m+" 分ごとに取得";},
    lastPoll:function(t){return "前回の取得 "+t+"（ローカル時刻）";}, total:function(n){return "累計 "+n.toLocaleString("ja-JP")+" 件を保存";},
    noPub:"ソースに公開時刻がない", dateOnly:function(d){return "公式は日付 "+d+" のみ";},
    official:function(t,du){return [["公式発表 "+t+"、"],[du+"後",1],["に検出"]];},
    hidden:function(d,du){return [["リポジトリ作成 "+d+"、"],[du+"後",1],["に公開一覧へ"]];},
    hfNew:function(t,du){return [["リポジトリ作成 "+t+"、"],[du+"後",1],["に検出"]];},
    trend:function(du,d){return [["アップロードから "+du+"後",1],["にトレンド入り（作成 "+d+"）"]];},
    repo:function(d,t){return "リポジトリ作成 "+d+"、"+t+" に初めて一覧に登場";},
    release:function(t,du){return [["リリース "+t+"、"],[du+"後",1],["に検出"]];},
    emptyDisc:"この種類のリアルタイム検出はまだありません。", seenTitle:"初回検出（ローカル時刻）",
    variants:function(n){return "+"+n+" 件の派生";}, showAll:function(n){return "全 "+n+" 件を表示";},
    chanOk:function(a,b){return a+"/"+b+" チャネルが正常";}, method:"採用した方法", gap:"既知の欠落",
    newest:function(d){return "最新 "+d;}, stale:" · 停滞",
    pending:"翻訳準備中：チャネルの説明が最近更新され、まだ翻訳されていません。",
    noiseSub:function(d,r){return "直近 "+d+" 日間に、全チャネルで日付付きの項目を "+r+" 件取得しました。公式ブログにはマーケティング、チュートリアル、SEO 記事が大量に混ざり、Hugging Face には LoRA や二次変換があふれ、同じモデルが異なるサイズや異なるチャネルで何度も現れます。各段階で除去した量は次のとおりです。";},
    flow:["元の項目","ルールで除外","派生 / 同一発表として統合","残った発表"],
    emptyFeed:"条件に合う項目はありません。", also:" · 他の掲載先：", sep:"、",
    dnote:function(s){return "時刻はすべてお使いのタイムゾーンで表示しています。時差には私たち自身の取りこぼしも含まれます。たとえば Kling 4.5 Preview は、当時ブログの sitemap が遅れていたうえにページ規則にバグがあったため、14 時間遅れて検出しました（どちらも修正済み）。日付しかない公式記事は時間単位の差を計算できません。監視は "+s+" に始まったばかりでサンプルが少なく、数値は時間とともに安定していきます。";},
    asof:function(t){return "前回の取得 "+t+"（ローカル時刻）。";},
    unavailable:"リアルタイムデータは一時的に利用できません。"
  };''',
}

# Source names that contain generic words or descriptions. Names not listed (HF org: x, GitHub releases: x)
# are reduced by short() in the page to the org / repo id, which is a proper name.
SRC = {
 "OpenAI News": ("OpenAI 新闻", "OpenAI ニュース"),
 "Anthropic News (official page)": ("Anthropic 新闻（官方页面）", "Anthropic ニュース（公式ページ）"),
 "Anthropic Research (community feed)": ("Anthropic 研究（社区镜像订阅源）", "Anthropic リサーチ（コミュニティのフィード）"),
 "Google DeepMind Blog": ("Google DeepMind 博客", "Google DeepMind ブログ"),
 "Google Blog - AI": ("Google 博客 · AI", "Google ブログ · AI"),
 "Google Blog - Gemini": ("Google 博客 · Gemini", "Google ブログ · Gemini"),
 "Google Developers Blog": ("Google 开发者博客", "Google デベロッパーブログ"),
 "Google Research Blog": ("Google 研究博客", "Google リサーチブログ"),
 "xAI News": ("xAI 新闻", "xAI ニュース"),
 "Meta AI Blog": ("Meta AI 博客", "Meta AI ブログ"),
 "Mistral AI News": ("Mistral AI 新闻", "Mistral AI ニュース"),
 "DeepSeek API News": ("DeepSeek API 新闻", "DeepSeek API ニュース"),
 "DeepSeek API Change Log": ("DeepSeek API 更新日志", "DeepSeek API 更新履歴"),
 "Moonshot/Kimi Platform Blog": ("Moonshot/Kimi 开放平台博客", "Moonshot/Kimi プラットフォームブログ"),
 "MiniMax News & Blog": ("MiniMax 新闻与博客", "MiniMax ニュース & ブログ"),
 "Hugging Face Blog": ("Hugging Face 博客", "Hugging Face ブログ"),
 "Runway News": ("Runway 新闻", "Runway ニュース"),
 "Runway Research": ("Runway 研究", "Runway リサーチ"),
 "Black Forest Labs Blog (FLUX)": ("Black Forest Labs 博客（FLUX）", "Black Forest Labs ブログ（FLUX）"),
 "Luma AI News": ("Luma AI 新闻", "Luma AI ニュース"),
 "Stability AI News": ("Stability AI 新闻", "Stability AI ニュース"),
 "Pika Blog": ("Pika 博客", "Pika ブログ"),
 "Kling AI Blog": ("Kling AI 博客", "Kling AI ブログ"),
 "HF Trending models (recent, liked)": ("HF 趋势榜 · 近期高赞模型", "HF トレンド · 最近の人気モデル"),
 "HF Trending text-to-video": ("HF 趋势榜 · 文生视频", "HF トレンド · テキストから動画"),
 "HF Trending text-to-image": ("HF 趋势榜 · 文生图", "HF トレンド · テキストから画像"),
 "HF Trending image-to-video": ("HF 趋势榜 · 图生视频", "HF トレンド · 画像から動画"),
 "GitHub new repos from AI labs": ("GitHub · AI 实验室新仓库", "GitHub · AI ラボの新規リポジトリ"),
 "Claude Platform release notes (official feed)": ("Claude Platform 更新说明（官方订阅源）", "Claude Platform リリースノート（公式フィード）"),
 "Qwen Research (qwen.ai official feed)": ("Qwen 研究（qwen.ai 官方订阅源）", "Qwen リサーチ（qwen.ai 公式フィード）"),
 "ChatGPT release notes": ("ChatGPT 更新说明", "ChatGPT リリースノート"),
 "Gemini API changelog": ("Gemini API 更新日志", "Gemini API 更新履歴"),
 "Gemini Apps release notes": ("Gemini 应用更新说明", "Gemini アプリのリリースノート"),
 "xAI/Grok API release notes": ("xAI/Grok API 更新说明", "xAI/Grok API リリースノート"),
 "Mistral release notes": ("Mistral 更新说明", "Mistral リリースノート"),
 "MiniMax API release notes (models)": ("MiniMax API 更新说明（模型）", "MiniMax API リリースノート（モデル）"),
 "Kimi blog (kimi.com, model releases)": ("Kimi 博客（kimi.com，模型发布）", "Kimi ブログ（kimi.com、モデル発表）"),
 "Google DeepMind site (blog + model pages, sitemap)": ("Google DeepMind 官网（博客 + 模型页，sitemap）", "Google DeepMind サイト（ブログ + モデルページ、sitemap）"),
 "Luma changelog": ("Luma 更新日志", "Luma 更新履歴"),
 "Luma model pages": ("Luma 模型页", "Luma モデルページ"),
 "Kling release notes": ("Kling 更新说明", "Kling リリースノート"),
 "Pika model pages": ("Pika 模型页", "Pika モデルページ"),
}

CHEV = '<svg class="chev" aria-hidden="true" fill="none" viewBox="0 0 10 6"><path stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="m1 1 4 4 4-4"/></svg>'


def theme_btn(s):
    return ('<button type="button" class="theme-toggle" aria-label="%s" title="%s">\n'
            '        <svg class="sun" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path stroke-linecap="round" d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>\n'
            '        <svg class="moon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>\n'
            '      </button>') % (s["theme_aria"], s["theme_title"])


def lang_switch(lang, s, sub=""):
    cur = dict((k, lbl) for k, _, lbl in SWITCH)[lang]
    items = []
    for k, flag, lbl in SWITCH:
        here = k == lang
        items.append('<a role="menuitem" href="%s" hreflang="%s" lang="%s"%s><span aria-hidden="true">%s</span><span>%s</span>%s</a>'
                     % (LANGS[k][4] + sub, {"en": "en", "zh": "zh", "ja": "ja"}[k], LANGS[k][1], ' aria-current="page"' if here else "",
                        flag, lbl, '<span class="ck" aria-hidden="true">✓</span>' if here else ""))
    return ('<div class="lang"><button type="button" class="lang-btn" aria-haspopup="true" aria-expanded="false" aria-label="%s: %s">'
            '<svg fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129"/></svg>'
            '%s<svg class="caret" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd"/></svg></button>'
            '<div class="lang-menu" role="menu">%s</div></div>') % (s["lang_aria"], cur, cur, "".join(items))


def check_js(html, dest):
    """Syntax-check the page script with node when it is installed (a broken table would blank the page)."""
    import shutil, subprocess, tempfile
    if not shutil.which("node"):
        return
    js = re.findall(r"<script>(.*?)<\/script>", html, re.S)[-1]
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(js)
    p = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
    Path(f.name).unlink()
    if p.returncode:
        sys.exit("script syntax error in %s:\n%s" % (dest, p.stderr[-800:]))


def subnav(lang, s, sub):
    if not sub:
        return ""
    mp = LANGS[lang][4]
    items = []
    for sb, _, _, _, key in PAGES:
        cur = ' aria-current="page"' if sb == sub else ""
        items.append('<a href="%s%s"%s>%s</a>' % (mp, sb, cur, s[key]))
    return '<nav class="subnav" aria-label="%s">%s</nav>\n  ' % (s["sub_aria"], "".join(items))


def build(lang, page):
    sub, body_name, tkey, dkey, _ = page
    out_dir, html_lang, P, og_locale, home_path = LANGS[lang]
    path = home_path + sub
    s = dict(STR[lang]); s.update(PSTR[lang])
    depth = (1 if out_dir else 0) + (1 if sub else 0)
    base = "../" * depth or "./"
    garden = [("/blog/", "nav_blog"), ("/garden/chaos/", "nav_chaos"), ("/garden/talks/", "nav_talks"),
              ("/garden/questions/", "nav_questions"), ("/garden/notes/", "nav_notes"), ("/garden/meditations/", "nav_meditations")]
    js = JS[lang] + "\n  " + JS2[lang]
    if "{SRC_ZH}" in js or "{SRC_JA}" in js:
        i = 0 if lang == "zh" else 1
        js = js.replace("{SRC_ZH}" if lang == "zh" else "{SRC_JA}", json.dumps({k: v[i] for k, v in SRC.items()}, ensure_ascii=False))
    s.update(
        html_lang=html_lang, og_locale=og_locale, P=P, MP=home_path, BASE=base, SELF_ABS=SITE + path,
        URL_en=SITE + LANGS["en"][4] + sub, URL_zh=SITE + LANGS["zh"][4] + sub, URL_ja=SITE + LANGS["ja"][4] + sub,
        title=s[tkey], desc=s[dkey], og_title=(s["og_title"] if not sub else s[tkey].replace(" | Redreamality", "")),
        SUBNAV=subnav(lang, s, sub), BODY=(ROOT / "site" / ("body_%s.html" % body_name)).read_text(encoding="utf-8").rstrip("\n"),
        OG_ALT="".join('<meta property="og:locale:alternate" content="%s">\n' % LANGS[k][3] for k in LANGS if k != lang),
        REDIRECT=REDIRECT if lang == "en" and not sub else "",
        CSS=(ROOT / "site" / "style.css").read_text(encoding="utf-8").rstrip("\n").replace("{{BASE}}", base),
        THEME_BTN=theme_btn(s), LANG_SWITCH=lang_switch(lang, s, sub), CHEV=CHEV,
        GARDEN_LINKS="".join('<li><a href="%s%s">%s</a></li>' % (P, u, s[k]) for u, k in garden),
        PROJECT_LINKS='<li><a href="%s/projects/">%s</a></li><li><a href="%s" aria-current="page">%s</a></li>' % (P, s["nav_all_projects"], home_path, s["nav_monitor"]),
        JS_T=js,
    )
    tpl = (ROOT / "site" / "page.html").read_text(encoding="utf-8")
    missing = set()

    def subst(m):
        k = m.group(1)
        if k not in s:
            missing.add(k)
            return m.group(0)
        return s[k]
    html = re.sub(r"\{\{(\w+)\}\}", subst, tpl)
    for _ in range(2):  # placeholders inside inserted fragments (body, CSS {{BASE}})
        html = re.sub(r"\{\{(\w+)\}\}", subst, html)
    if missing:
        sys.exit("missing strings for %s: %s" % (lang, ", ".join(sorted(missing))))
    dest = ROOT / "docs" / out_dir / sub / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    check_js(html, dest)
    print("wrote", dest.relative_to(ROOT), len(html), "bytes")


if __name__ == "__main__":
    keys = set(STR["en"]) | set(PSTR["en"])
    for lg in STR:
        if set(STR[lg]) | set(PSTR[lg]) != keys or set(STR[lg]) & set(PSTR[lg]):
            sys.exit("string tables differ: %s" % sorted((set(STR[lg]) | set(PSTR[lg])) ^ keys))
    sys.path.insert(0, str(ROOT))
    from export_showcase import INNER_PAGES  # sitemap must list exactly the pages built here
    if INNER_PAGES != [p[0] for p in PAGES if p[0]]:
        sys.exit("export_showcase.INNER_PAGES differs from PAGES: %s" % INNER_PAGES)
    for lg in LANGS:
        for pg in PAGES:
            build(lg, pg)
