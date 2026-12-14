#!/usr/bin/env python3
"""Export a sanitized snapshot (docs/data.json) for the static showcase page.

Reads data/monitor.db, data/status.json and sources.json. Only public fields
are exported: names, public URLs, titles, timestamps, health booleans.
Never exports errors, local paths, PIDs, or the user-agent string.
"""
import json, re, sqlite3, sys
from filters import dedupe, is_noise
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "data.json"
SITEMAP_OUT = ROOT / "docs" / "sitemap.xml"
SITE_URL = "https://redreamality.com/model-monitor/"  # listed in the redreamality.com sitemap index
N_ITEMS = 28
PER_SOURCE_CAP = 2
MAX_AGE_DAYS = 60  # 'recent signals' only
# showcase tab -> (label, quota of recent items, monitor categories)
TABS = {
    "llm":    ("LLM",             8, {"llm"}),
    "media":  ("Video & Image",   5, {"media"}),
    "hf":     ("Hugging Face",    8, {"hf_org", "hf_trending"}),
    "github": ("GitHub",          7, {"github_release", "github_new_repos", "github_hot"}),
}
CAT2TAB = {c: t for t, (_, _, cs) in TABS.items() for c in cs}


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


def main():
    cfg = json.loads((ROOT / "sources.json").read_text())
    status = json.loads((ROOT / "data" / "status.json").read_text())
    db = sqlite3.connect(ROOT / "data" / "monitor.db")
    db.row_factory = sqlite3.Row

    health = {r["source_id"]: r for r in db.execute("select * from source_health")}
    sources = []
    for s in cfg["sources"]:
        if not s.get("enabled", True):
            continue
        h = health.get(s["id"])
        ok = bool(h and h["last_status"] == "ok" and (h["consecutive_failures"] or 0) == 0)
        sources.append({
            "id": s["id"], "name": s["name"], "tab": CAT2TAB.get(s["category"], "github"),
            "kind": s["kind"], "url": source_link(s), "ok": ok,
        })
    healthy = sum(s["ok"] for s in sources)

    tabs = []
    for t, (label, _, _) in TABS.items():
        ss = [s for s in sources if s["tab"] == t]
        tabs.append({"id": t, "label": label, "sources": len(ss), "healthy": sum(s["ok"] for s in ss)})

    # recent items: noise-filtered, de-duplicated (families/cross-source), quota per tab, cap per source
    names = {s["id"]: s["name"] for s in sources}
    rows = [dict(r) for r in db.execute(
        "select source_id, category, title, url, published_at ts from items "
        "where url like 'https://%' and title is not null and published_at is not null "
        "order by published_at desc limit 1500")]
    for r in rows:
        r["title"] = " ".join(r["title"].split())
    rows = [r for r in rows if r["source_id"] in names and CAT2TAB.get(r["category"]) and not is_noise(r, strict=True)]
    picked, per_tab, per_src = [], {t: 0 for t in TABS}, {}
    cutoff = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
    rows = [r for r in rows if r['ts'] >= cutoff]
    for r in dedupe(rows):
        tab = CAT2TAB[r["category"]]
        if per_tab[tab] >= TABS[tab][1] or per_src.get(r["source_id"], 0) >= PER_SOURCE_CAP:
            continue
        title = r["title"]
        if len(title) > 140:
            title = title[:137].rstrip() + "…"
        it = {"title": title, "tab": tab, "source": names[r["source_id"]], "time": r["ts"], "url": r["url"]}
        if r["variants"]:
            it["variants"] = len(r["variants"])
        picked.append(it)
        per_tab[tab] += 1
        per_src[r["source_id"]] = per_src.get(r["source_id"], 0) + 1
    picked.sort(key=lambda x: x["time"], reverse=True)
    picked = picked[:N_ITEMS]

    lc = status.get("last_cycle", {})
    data = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overview": {
            "sources_total": len(sources),
            "sources_healthy": healthy,
            "interval_min": cfg["settings"]["interval_sec"] // 60,
            "last_poll_at": lc.get("finished_at") or status.get("updated_at"),
            "items_total": status.get("items_total") or db.execute("select count(*) from items").fetchone()[0],
            "tabs": tabs,
        },
        "sources": sources,
        "items": picked,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    # sitemap for the redreamality.com index: one page, lastmod = this snapshot's real time.
    # deploy_showcase.py commits it together with data.json, so it only moves when the page does.
    SITEMAP_OUT.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}</loc><lastmod>{data["generated_at"]}</lastmod></url>\n'
        '</urlset>\n')
    print(f"wrote {OUT}: {len(sources)} sources ({healthy} healthy), {len(picked)} items")


if __name__ == "__main__":
    sys.exit(main())
