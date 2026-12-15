#!/usr/bin/env python3
"""Export a sanitized snapshot (docs/data.json) for the static showcase page.

Reads data/monitor.db, data/status.json, sources.json and SITE_SOURCES.md. Only public
fields are exported: names, public URLs, titles, timestamps, health booleans and
aggregate counts. Never exports errors, local paths, PIDs, or the user-agent string.

Besides the plain release feed ("items"), the snapshot carries what the monitor knows
that the official pages do not show (the page's "incremental" sections):
  discoveries  items the monitor caught live: official time vs. first-seen time,
               HF repos created long before they became visible, trending entries
  sites        per-site channel decision + known gaps + live health + newest entry per dated feed
  noise        how much raw input the filters / variant merge removed
Everything is derived from stored rows; apart from the rolling windows nothing depends
on "now", so content only changes when the database does (or a window boundary
passes), which keeps deploy_showcase.py's change detection quiet.
"""
import hashlib, json, re, sqlite3, statistics, sys
from filters import dedupe, is_noise, noise_reason
from classify import classify, VENDOR_NAME
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "data.json"
SITEMAP_OUT = ROOT / "docs" / "sitemap.xml"
SITE_URL = "https://redreamality.com/model-monitor/"  # listed in the redreamality.com sitemap index
# language pages built by tools/build_pages.py (en default at the root, like redreamality.com)
PAGE_LANGS = [("en", SITE_URL), ("zh", SITE_URL + "cn/"), ("ja", SITE_URL + "ja/")]
# inner pages (same path under each language). Keep in sync with PAGES in tools/build_pages.py
INNER_PAGES = ["discoveries/", "channels/", "noise/", "releases/", "how/"]
# hand-written en/ja translations of the SITE_SOURCES.md rows; an entry is only used while its
# zh_sha still matches the row, so a changed fact never ships with an outdated translation
SITE_I18N = ROOT / "site_i18n.json"
N_ITEMS = 240          # release list page (the home page does not render it)
PER_SOURCE_CAP = 15
MAX_AGE_DAYS = 60       # 'recent signals' + noise ledger window
DISCOVERY_DAYS = 30     # live-discovery log window (by first_seen_at)
N_DISCOVERIES = 60
WARMUP_SEC = 3600       # ignore rows a source produced within its first hour of polling
HF_HIDDEN_H = 2.0       # HF repo visible this many hours after createdAt => it was hidden/private (polls are 15 min)
# showcase tab -> (label, quota of recent items, monitor categories)
TABS = {
    "llm":    ("LLM",             70, {"llm"}),
    "media":  ("Video & Image",   40, {"media"}),
    "hf":     ("Hugging Face",    90, {"hf_org", "hf_trending"}),
    "github": ("GitHub",          40, {"github_release", "github_new_repos", "github_hot"}),
}
CAT2TAB = {c: t for t, (_, _, cs) in TABS.items() for c in cs}
# SITE_SOURCES.md row (matched on the start of the site cell) -> regex over source ids
SITE_IDS = [
    ("OpenAI", r"openai|chatgpt"), ("Anthropic", r"anthropic|claude"),
    ("Google", r"deepmind|google|gemini|gemma"), ("xAI", r"(^|_)xai"), ("Meta", r"meta|facebook"),
    ("Mistral", r"mistral"), ("DeepSeek", r"deepseek"), ("Qwen", r"qwen"), ("Moonshot", r"moonshot|kimi"),
    ("MiniMax", r"minimax"), ("Hugging Face", r"^hf_blog$|^hf_trending"), ("Runway", r"runway"),
    ("Black Forest", r"bfl|black-forest"), ("Luma", r"luma"), ("Kling", r"kling|kwai"),
    ("Stability", r"stability"), ("Pika", r"pika"), ("Z.ai", r"zai"), ("字节", r"bytedance|tencent"),
]
NOISE_LABEL = {"blog": "营销 / 教程 / SEO 文章", "derivative": "LoRA / 合并 / 转制 / 去审查微调",
               "prerelease": "nightly / alpha / beta / rc 预发布", "nav": "栏目标题 / 空标题",
               "tooling": "SDK / demo / 文档类仓库"}
DATED_KINDS = {"rss", "html_changelog", "html_headings"}
MD_MARKUP = re.compile(r"\*\*|\x60")


def source_link(s):
    k = s["kind"]
    if k == "hf_org":
        return f"https://huggingface.co/{s['org']}"
    if k == "hf_trending":
        return "https://huggingface.co/models?sort=trending"
    if k == "github_releases":
        return f"https://github.com/{s['repo']}/releases"
    if k == "github_org_repos":
        return "https://github.com/orgs/" + s["orgs"][0]
    if k == "github_search":
        return "https://github.com/search?type=repositories&s=stars&o=desc&q=" + re.sub(r"[^\w:>]+", "+", s["query"].split(" created")[0])
    return s.get("url", "")


VIA_ID = {"rss": "rss", "html_changelog": "changelog", "html_headings": "headings", "hf_org": "hf_org",
          "hf_trending": "hf_trending", "github_releases": "gh_releases", "github_org_repos": "gh_new_repos",
          "github_search": "gh_search"}


def via_id(s):
    """Language-neutral id of via(s); the pages translate it."""
    if s["kind"] == "html_links":
        return "sitemap_page" if s.get("sitemap") else "page"
    return VIA_ID.get(s["kind"], s["kind"])


def site_sha(row):
    return hashlib.sha1(json.dumps([row["site"], row["method"], row["gap"]], ensure_ascii=False).encode()).hexdigest()[:12]


def via(s):
    k = s["kind"]
    if k == "html_links":
        return "sitemap + 页面" if s.get("sitemap") else "页面抓取"
    return {"rss": "RSS", "html_changelog": "更新日志", "html_headings": "更新页", "hf_org": "HF 组织",
            "hf_trending": "HF 趋势榜", "github_releases": "GitHub Releases", "github_org_repos": "GitHub 新仓库",
            "github_search": "GitHub 搜索"}.get(k, k)


def _dt(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _hours(a, b):
    return round((_dt(a) - _dt(b)).total_seconds() / 3600, 1)


def _clip(t, n=140):
    t = " ".join((t or "").split())
    return t if len(t) <= n else t[:n - 3].rstrip() + "…"


def parse_site_table():
    """The hand-written decision table in SITE_SOURCES.md is the single source of truth for methods/gaps."""
    try:
        md = (ROOT / "SITE_SOURCES.md").read_text(encoding="utf-8")
    except Exception:
        return []
    rows, on = [], False
    for line in md.splitlines():
        if line.startswith("| 站点"):
            on = True
            continue
        if not on:
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or set(cells[0]) <= set("-: "):
            continue
        clean = [MD_MARKUP.sub("", c) for c in cells[:4]]
        rows.append(dict(site=clean[0], method=clean[1], fallback=clean[2], gap=clean[3]))
    return rows


def main():
    cfg = json.loads((ROOT / "sources.json").read_text())
    status = json.loads((ROOT / "data" / "status.json").read_text())
    db = sqlite3.connect(ROOT / "data" / "monitor.db")
    db.row_factory = sqlite3.Row

    health = {r["source_id"]: r for r in db.execute("select * from source_health")}
    newest = {r["source_id"]: r["ts"] for r in db.execute(
        "select source_id, max(published_at) ts from items where published_at is not null group by source_id")}
    sources = []
    for s in cfg["sources"]:
        if not s.get("enabled", True):
            continue
        h = health.get(s["id"])
        ok = bool(h and h["last_status"] == "ok" and (h["consecutive_failures"] or 0) == 0)
        sources.append({
            "id": s["id"], "name": s["name"], "tab": CAT2TAB.get(s["category"], "github"),
            "kind": s["kind"], "via": via(s), "via_id": via_id(s), "url": source_link(s), "ok": ok,
            # newest dated entry, only for channels that date every entry (feeds / changelogs);
            # page/sitemap scrapes keep most history undated, HF / GitHub reflect release cadence, not channel lag
            "newest": newest.get(s["id"]) if s["kind"] in DATED_KINDS else None,
        })
    healthy = sum(s["ok"] for s in sources)
    names = {s["id"]: s["name"] for s in sources}

    tabs = []
    for t, (label, _, _) in TABS.items():
        ss = [s for s in sources if s["tab"] == t]
        tabs.append({"id": t, "label": label, "sources": len(ss), "healthy": sum(s["ok"] for s in ss)})

    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=MAX_AGE_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')

    # recent items: noise-filtered, de-duplicated (families/cross-source), quota per tab, cap per source
    raw = [dict(r) for r in db.execute(
        "select source_id, category, title, url, summary, published_at ts from items "
        "where url like 'https://%' and title is not null and published_at is not null "
        "order by published_at desc limit 3000")]
    for r in raw:
        r["title"] = " ".join(r["title"].split())
    raw = [r for r in raw if r["source_id"] in names and CAT2TAB.get(r["category"]) and r["ts"] >= cutoff]
    reasons = {}
    for r in raw:
        why = noise_reason(r, strict=True)
        if why:
            reasons[why] = reasons.get(why, 0) + 1
    rows = [r for r in raw if not is_noise(r, strict=True)]
    groups = dedupe(rows)
    picked, per_tab, per_src = [], {t: 0 for t in TABS}, {}
    for r in groups:
        tab = CAT2TAB[r["category"]]
        if per_tab[tab] >= TABS[tab][1] or per_src.get(r["source_id"], 0) >= PER_SOURCE_CAP:
            continue
        it = {"title": _clip(r["title"]), "tab": tab, "source": names[r["source_id"]], "time": r["ts"], "url": r["url"]}
        it.update(classify(r["source_id"], r["category"], r["title"], r["url"], r.get("summary")))
        if r["variants"]:
            it["variants"] = len(r["variants"])
        also = sorted({names[m["source_id"]] for m in r["members"]} - {names[r["source_id"]]})
        if also:
            it["also"] = also
        picked.append(it)
        per_tab[tab] += 1
        per_src[r["source_id"]] = per_src.get(r["source_id"], 0) + 1
    picked.sort(key=lambda x: x["time"], reverse=True)
    picked = picked[:N_ITEMS]

    noise = {
        "window_days": MAX_AGE_DAYS, "raw": len(raw), "filtered": len(raw) - len(rows),
        "merged": len(rows) - len(groups), "kept": len(groups),
        "reasons": [{"id": k, "label": NOISE_LABEL.get(k, k), "n": v}
                    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1])],
    }

    # live discoveries: rows the monitor saw appear after its own baseline (is_baseline = 0)
    dcut = (now - timedelta(days=DISCOVERY_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
    live = [dict(r) for r in db.execute(
        "select source_id, category, title, url, summary, published_at, first_seen_at ts from items "
        "where is_baseline = 0 and url like 'https://%' and title is not null and first_seen_at >= ?", (dcut,))]
    for r in live:
        r["title"] = " ".join(r["title"].split())
    # a source's first hour is warm-up (paging / ordering settles), not evidence of when something appeared
    src_start = {r["source_id"]: r["t"] for r in db.execute("select source_id, min(first_seen_at) t from items group by source_id")}
    live = [r for r in live if r["source_id"] in names and CAT2TAB.get(r["category"]) and not is_noise(r, strict=True)
            and (_dt(r["ts"]) - _dt(src_start[r["source_id"]])).total_seconds() >= WARMUP_SEC]
    discoveries = []
    for r in dedupe(live):
        cat, pub, seen = r["category"], r["published_at"], r["ts"]
        d = {"title": _clip(r["title"]), "tab": CAT2TAB[cat], "source": names[r["source_id"]],
             "url": r["url"], "seen": seen, "published": pub}
        d.update(classify(r["source_id"], cat, r["title"], r["url"], r.get("summary")))
        lag = _hours(seen, pub) if pub and _dt(pub) else None
        date_only = bool(pub and pub.endswith("T00:00:00Z"))
        if cat == "hf_trending":
            d["type"] = "trending"           # published = HF createdAt; seen = entered the trending top-N
        elif cat == "hf_org":
            d["type"] = "hf_hidden" if lag is not None and lag > HF_HIDDEN_H else "hf_new"
        elif cat in ("llm", "media"):
            d["type"] = "official"
        elif cat == "github_release":
            d["type"] = "release"
        else:
            d["type"] = "repo"               # published = repo created_at; seen = surfaced in the lab-org / hot search
        if lag is not None:
            d["lag_h"] = max(lag, 0.0)
        if date_only:
            d["date_only"] = True
        if r["variants"]:
            d["variants"] = len(r["variants"])
        discoveries.append(d)
    discoveries.sort(key=lambda x: x["seen"], reverse=True)
    discoveries = discoveries[:N_DISCOVERIES]
    timed = [d["lag_h"] for d in discoveries
             if d["type"] in ("official", "hf_new", "release") and "lag_h" in d and not d.get("date_only")]

    # per-site channel table (methods / gaps from SITE_SOURCES.md, health + freshness from the db)
    try:
        site_tr = json.loads(SITE_I18N.read_text(encoding="utf-8"))
    except Exception:
        site_tr = {}
    sites, untranslated = [], []
    for row in parse_site_table():
        rx = next((r for k, r in SITE_IDS if row["site"].startswith(k)), None)
        ids = [s["id"] for s in sources if rx and re.search(rx, s["id"], re.I)]
        site = dict(row, sources=ids)
        tr = site_tr.get(row["site"])
        if tr and tr.get("zh_sha") == site_sha(row):
            site["i18n"] = {lg: tr[lg] for lg in ("en", "zh", "ja") if lg in tr}
        else:
            untranslated.append(row["site"])
        sites.append(site)

    lc = status.get("last_cycle", {})
    first_seen = db.execute("select min(first_seen_at) from items").fetchone()[0]
    data = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overview": {
            "sources_total": len(sources),
            "sources_healthy": healthy,
            "interval_min": cfg["settings"]["interval_sec"] // 60,
            "last_poll_at": lc.get("finished_at") or status.get("updated_at"),
            "items_total": status.get("items_total") or db.execute("select count(*) from items").fetchone()[0],
            "monitoring_since": first_seen,
            "live_found": len(discoveries),
            "hf_hidden": sum(d["type"] == "hf_hidden" for d in discoveries),
            "median_lag_h": round(statistics.median(timed), 1) if timed else None,
            "timed_n": len(timed),
            "tabs": tabs,
        },
        "sources": sources,
        "sites": sites,
        "discoveries": discoveries,
        "noise": noise,
        "items": picked,
        "vendors": {k: VENDOR_NAME[k] for k in sorted({x["vendor"] for x in picked + discoveries}, key=lambda v: VENDOR_NAME[v])},
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    # sitemap for the redreamality.com index: the three language pages with hreflang alternates,
    # lastmod = this snapshot's real time. deploy_showcase.py commits it together with data.json,
    # so it only moves when the page does.
    urls = ""
    for sub in [""] + INNER_PAGES:
        alts = "".join(f'    <xhtml:link rel="alternate" hreflang="{lg}" href="{u}{sub}"/>\n' for lg, u in PAGE_LANGS)
        alts += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE_URL}{sub}"/>\n'
        urls += "".join(f'  <url>\n    <loc>{u}{sub}</loc>\n    <lastmod>{data["generated_at"]}</lastmod>\n{alts}  </url>\n'
                        for _, u in PAGE_LANGS)
    SITEMAP_OUT.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + urls + '</urlset>\n')
    print(f"wrote {OUT}: {len(sources)} sources ({healthy} healthy), {len(picked)} items, "
          f"{len(discoveries)} discoveries, {len(sites)} sites"
          + (f"; untranslated sites (update site_i18n.json): {', '.join(untranslated)}" if untranslated else ""))


if __name__ == "__main__":
    sys.exit(main())
