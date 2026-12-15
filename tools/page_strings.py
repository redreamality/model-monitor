"""Strings for the home page entries, the inner pages and the list filters (all three languages).

PSTR[lang]  -> HTML placeholders merged into build_pages.STR[lang]
JS2[lang]   -> 'var T2 = {...}' appended after the page's T table (filters, entry meta lines)
Every language is written out in full: no page ever falls back to another language.
"""

PSTR = {
"en": dict(
  sub_aria="Model Monitor sections", sub_home="Overview",
  home_lead="An always-on monitor for new AI models. It records when each release was first seen, and what official pages leave out.",
  e1h="Discovery log", e1p="What we caught live, and how late.",
  e2h="Channel audit", e2p="Which official channels lag or go quiet.",
  e3h="Noise ledger", e3p="How much was filtered out to keep the list clean.",
  e4h="Releases, last 60 days", e4p="Browse by vendor, license and use case.",
  e5h="How it works", e5p="Code does the watching; the bot checks the code.",
  latest_h="Latest caught", latest_all="All discoveries",
  back_home="Model Monitor",
  t_disc="Discovery log — Model Monitor | Redreamality", d_disc="Models the monitor caught live: official time vs. first-seen time, Hugging Face repos created long before going public, trending entries. Filter by vendor, open or closed, use case and channel.",
  t_chan="Channel audit — Model Monitor | Redreamality", d_chan="How each AI lab's site is watched: homepage, blog, changelog, sitemap and RSS checked one by one, with chosen methods, known gaps and live channel health.",
  t_noise="Noise ledger — Model Monitor | Redreamality", d_noise="How much raw input the monitor filters out in the last 60 days, by reason, and how many items are merged as variants.",
  t_rel="Releases, last 60 days — Model Monitor | Redreamality", d_rel="New AI model releases of the last 60 days, filtered and de-duplicated. Filter by vendor, open or closed, use case and source channel.",
  t_how="How it works — Model Monitor | Redreamality", d_how="Always-on collection, SQLite dedup, filtering at read time and bot patrol: how the Model Monitor is built.",
  filters_aria="Filters", f_note_h="How these labels are decided",
  f_note_vendor="<b>Vendor</b> follows where an item was published: an official blog or release notes belong to that lab, an organization on Hugging Face or GitHub to its owner. Individual and small accounts, such as those on the trending list, are grouped under Other and never attributed to a lab.",
  f_note_open="<b>Open or closed</b> follows the release channel, not the vendor. Model repos on Hugging Face and GitHub release downloadable weights or source, so they count as open. A post on a closed lab's own site or API counts as closed, as does a post that names a closed family such as Gemini. A post that says neither, or a repo that is not a model, stays undetermined; names are never used to guess.",
  f_note_scene="<b>Use case</b> comes from the Hugging Face task tag when there is one, otherwise from the title and the feed it appeared in. An item can belong to several use cases. Product updates and non-model repos stay unclassified instead of being forced into a category.",
),
"zh": dict(
  sub_aria="模型监控分区", sub_home="总览",
  home_lead="AI 新模型常驻监控。记录每个发布我们何时第一次看到，以及官网没有告诉你的部分。",
  e1h="发现记录", e1p="我们实时捕获了什么，晚了多久。",
  e2h="渠道体检", e2p="哪些官方渠道滞后或停更。",
  e3h="降噪账本", e3p="为了让列表干净，过滤掉了多少。",
  e4h="近 60 天发布", e4p="按厂家、开源闭源和功能场景浏览。",
  e5h="工作方式", e5p="代码负责盯，机器人负责检查代码。",
  latest_h="最新捕获", latest_all="全部发现记录",
  back_home="模型监控",
  t_disc="发现记录 — 模型监控 | Redreamality", d_disc="监控实时捕获的模型：官网时间与我们首次看到的时间对比、Hugging Face 上先建仓后公开的仓库、趋势入榜。可按厂家、开源闭源、功能场景和渠道筛选。",
  t_chan="渠道体检 — 模型监控 | Redreamality", d_chan="每家 AI 实验室的站点是怎么盯的：首页、博客、更新日志、sitemap 和 RSS 逐一检查，附选定的抓取方式、已知缺口和渠道实时状态。",
  t_noise="降噪账本 — 模型监控 | Redreamality", d_noise="近 60 天监控按原因过滤掉了多少原始条目，以及合并成变体的数量。",
  t_rel="近 60 天发布 — 模型监控 | Redreamality", d_rel="近 60 天的 AI 新模型发布，已过滤、已去重。可按厂家、开源闭源、功能场景和来源渠道筛选。",
  t_how="工作方式 — 模型监控 | Redreamality", d_how="常驻采集、SQLite 去重、读时过滤和机器人巡检：模型监控是怎么搭起来的。",
  filters_aria="筛选", f_note_h="这些标签是怎么判定的",
  f_note_vendor="<b>厂家</b>看条目发布在哪里：官方博客和更新说明归对应实验室，Hugging Face 或 GitHub 上的组织归其所有者。趋势榜上的个人和小型账号统一归到「其他」，不会硬算到某家厂商头上。",
  f_note_open="<b>开源或闭源</b>按发布渠道判断，不按厂家一刀切。Hugging Face 和 GitHub 上的模型仓库提供可下载的权重或源码，算开源；闭源厂商在自家官网或 API 上的发布算闭源，标题明确点名 Gemini 这类闭源系列的官方文章也算。官方文章没有说明、或仓库本身不是模型的，标为未判定，不凭名字猜测。",
  f_note_scene="<b>功能场景</b>优先取 Hugging Face 的任务标签，没有标签时依据标题和所在订阅源判断，一条可以属于多个场景。产品更新、非模型仓库这类不像模型场景的条目，保持未分类，不硬塞进某个场景。",
),
"ja": dict(
  sub_aria="モデルモニターのセクション", sub_home="概要",
  home_lead="AI 新モデルの常時モニター。各リリースを最初に確認した時刻と、公式ページが伝えない情報を記録します。",
  e1h="発見ログ", e1p="リアルタイムで捉えたものと、その遅れ。",
  e2h="チャネル診断", e2p="遅れている、または止まっている公式チャネル。",
  e3h="ノイズ台帳", e3p="一覧をきれいに保つために除外した量。",
  e4h="直近 60 日のリリース", e4p="ベンダー、公開形態、用途で絞り込めます。",
  e5h="仕組み", e5p="コードが見張り、ボットがコードを点検します。",
  latest_h="最新の検出", latest_all="発見ログをすべて見る",
  back_home="モデルモニター",
  t_disc="発見ログ — モデルモニター | Redreamality", d_disc="モニターがリアルタイムで捉えたモデル。公式の時刻と初検出時刻の比較、公開よりずっと前に作成された Hugging Face リポジトリ、トレンド入り。ベンダー、公開形態、用途、チャネルで絞り込めます。",
  t_chan="チャネル診断 — モデルモニター | Redreamality", d_chan="各 AI ラボのサイトの監視方法。トップページ、ブログ、更新履歴、サイトマップ、RSS を一つずつ確認し、採用した取得方法、既知の抜け、チャネルの稼働状況を掲載します。",
  t_noise="ノイズ台帳 — モデルモニター | Redreamality", d_noise="直近 60 日に理由別で除外した生データの量と、バリアントとして統合した件数。",
  t_rel="直近 60 日のリリース — モデルモニター | Redreamality", d_rel="直近 60 日の AI 新モデルのリリース。フィルタ済みで重複を統合しています。ベンダー、公開形態、用途、ソースで絞り込めます。",
  t_how="仕組み — モデルモニター | Redreamality", d_how="常時収集、SQLite による重複排除、読み出し時のフィルタ、ボットの巡回。モデルモニターの構成を紹介します。",
  filters_aria="絞り込み", f_note_h="ラベルの判定方法",
  f_note_vendor="<b>ベンダー</b>は公開された場所で決めます。公式ブログやリリースノートはそのラボ、Hugging Face や GitHub の組織はその所有者に属します。トレンド一覧にある個人や小規模のアカウントは「その他」にまとめ、特定のラボには紐づけません。",
  f_note_open="<b>オープンかクローズドか</b>は、ベンダーではなくリリースのチャネルで判断します。Hugging Face と GitHub のモデルリポジトリは重みやソースをダウンロードできるためオープンとし、クローズドなラボが自社サイトや API で出した発表はクローズドとします。Gemini のようなクローズドなシリーズを名指しした公式記事も同様です。どちらとも書かれていない記事や、モデルではないリポジトリは未判定とし、名前からの推測はしません。",
  f_note_scene="<b>用途</b>は、Hugging Face のタスクタグがあればそれを使い、なければタイトルと掲載元のフィードから判断します。1 件が複数の用途に属することもあります。製品アップデートやモデルではないリポジトリは、無理に分類せず未分類のままにします。",
),
}

JS2 = {
"en": r'''var T2 = {
    searchPh:"Search titles or sources…", searchAria:"Search",
    dim:{vendor:"Vendor", open:"Open / closed", scene:"Use case", channel:"Source channel", type:"How it was found"},
    open:{open:"Open", closed:"Closed", unknown:"Undetermined"},
    scene:{chat:"Chat & language models", agent:"Agents", video:"Video generation & processing", image:"Image generation & editing", audio:"Voice, audio & music", code:"Code", spatial:"3D, spatial & vision", none:"Unclassified"},
    channel:{official:"Official site", hf_org:"Hugging Face org", hf_trending:"Hugging Face trending", github:"GitHub"},
    vendor:{other:"Other"}, allVendors:"All vendors",
    count:function(n,t){return n===t ? t+" items" : n+" of "+t+" items";}, reset:"Reset filters",
    mDisc:function(n){return n+" caught live";}, mChan:function(n,a,b){return n+" sites · "+a+"/"+b+" channels healthy";},
    mNoise:function(p,n){return p+"% filtered of "+n;}, mRel:function(n){return n+" releases";}, mHow:"4 steps"
  };''',
"zh": r'''var T2 = {
    searchPh:"搜索标题或来源…", searchAria:"搜索",
    dim:{vendor:"厂家", open:"开源 / 闭源", scene:"功能场景", channel:"来源渠道", type:"发现方式"},
    open:{open:"开源", closed:"闭源", unknown:"未判定"},
    scene:{chat:"通用对话与语言模型", agent:"智能体", video:"视频生成与处理", image:"图像生成与编辑", audio:"语音、音频与音乐", code:"代码", spatial:"三维、空间与视觉理解", none:"未分类"},
    channel:{official:"官网", hf_org:"Hugging Face 组织", hf_trending:"Hugging Face 趋势榜", github:"GitHub"},
    vendor:{other:"其他", tencent:"腾讯", bytedance:"字节跳动", xiaomi:"小米"}, allVendors:"全部厂家",
    count:function(n,t){return n===t ? "共 "+t+" 条" : "显示 "+n+" / "+t+" 条";}, reset:"重置筛选",
    mDisc:function(n){return "实时捕获 "+n+" 条";}, mChan:function(n,a,b){return n+" 个站点 · "+a+"/"+b+" 个渠道正常";},
    mNoise:function(p,n){return "过滤 "+p+"%，共 "+n+" 条";}, mRel:function(n){return n+" 条发布";}, mHow:"4 个环节"
  };''',
"ja": r'''var T2 = {
    searchPh:"タイトルまたはソースを検索…", searchAria:"検索",
    dim:{vendor:"ベンダー", open:"オープン / クローズド", scene:"用途", channel:"ソース", type:"発見の種類"},
    open:{open:"オープン", closed:"クローズド", unknown:"未判定"},
    scene:{chat:"汎用対話・言語モデル", agent:"エージェント", video:"動画生成・動画処理", image:"画像生成・編集", audio:"音声・オーディオ・音楽", code:"コード", spatial:"3D・空間・視覚理解", none:"未分類"},
    channel:{official:"公式サイト", hf_org:"Hugging Face 組織", hf_trending:"Hugging Face トレンド", github:"GitHub"},
    vendor:{other:"その他", tencent:"テンセント", bytedance:"バイトダンス", xiaomi:"シャオミ"}, allVendors:"すべてのベンダー",
    count:function(n,t){return n===t ? "全 "+t+" 件" : t+" 件中 "+n+" 件を表示";}, reset:"絞り込みを解除",
    mDisc:function(n){return "リアルタイム検出 "+n+" 件";}, mChan:function(n,a,b){return n+" サイト · "+a+"/"+b+" チャネルが正常";},
    mNoise:function(p,n){return n+" 件中 "+p+"% を除外";}, mRel:function(n){return n+" 件のリリース";}, mHow:"4 つのステップ"
  };''',
}
