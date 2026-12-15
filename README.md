# model-monitor

> **Live showcase:** <https://redreamality.com/model-monitor/> (GitHub Pages, served from `docs/`; also reachable at <https://redreamality.github.io/model-monitor/>)


Resident AI new-model monitoring service covering major LLM labs, video/image generation labs, Hugging Face organizations & trending models, and GitHub model/inference-engine releases.

## Structure

- `sources.json` — Monitored sources & polling configuration (hot-reloaded every cycle)
- `monitor.py` — Main polling loop with per-source timeouts, error isolation, SQLite deduplication, and baseline seeding
- `run.sh` — Daemon lifecycle helper (`start|stop|restart|status`)
- `check.py` — Health check & new-item query CLI (`--health`, `--new`, `--mark-notified`, `--recent`)
- `deploy_showcase.py` — Auto-deploys `docs/data.json` to GitHub Pages after each polling cycle (called by `monitor.py`; manual: `python3 deploy_showcase.py --force`)
- `export_showcase.py` — Exports a sanitized snapshot (`docs/data.json`) from `data/monitor.db`, `data/status.json` and `sources.json` for the showcase page
- `docs/` — Static showcase pages: `index.html` (English, default), `cn/index.html` (Chinese), `ja/index.html` (Japanese), one shared `data.json` + `fonts/`; shares header, footer, fonts, theme and language scheme with redreamality.com
- `site/page.html`, `site/style.css`, `tools/build_pages.py` — template, styles and per-language string tables the three pages are generated from
- `site_i18n.json` — English / Japanese translations of the `SITE_SOURCES.md` channel table, keyed by a hash of the Chinese row
- `data/` — Runtime state (`monitor.db`, `monitor.pid`, `status.json`, gitignored)
- `logs/` — Rotating logs (`monitor.log`, gitignored)

## Usage

```bash
# Seed baseline once
python3 monitor.py --once --baseline

# Start / inspect / stop resident daemon
./run.sh start
./run.sh status
./run.sh stop

# Health check & newly discovered items
python3 check.py --health --json
python3 check.py --new --json
python3 check.py --mark-notified
python3 check.py --recent 10
```

## Showcase page

Three single-language pages, matching redreamality.com's i18n scheme (English default without prefix, Chinese under `cn/`, Japanese under `ja/`):

| URL | file | `<html lang>` |
| --- | --- | --- |
| <https://redreamality.com/model-monitor/> | `docs/index.html` | `en` |
| <https://redreamality.com/model-monitor/cn/> | `docs/cn/index.html` | `zh-CN` |
| <https://redreamality.com/model-monitor/ja/> | `docs/ja/index.html` | `ja` |

They are generated, not hand-edited: change `site/page.html` / `site/style.css` or the string tables in `tools/build_pages.py`, then run `python3 tools/build_pages.py` and commit `docs/`. Each page takes every visible string, aria label and generated sentence from its own table, so no page mixes languages (model titles and product / org names stay as published). All three read the same `data.json`. `export_showcase.py` (and so the auto-deploy) never writes the HTML.

Language-neutral fields in `data.json` let the pages translate data: `sources[].via_id`, `noise.reasons[].id`, and `sites[].i18n.{en,ja}` (copied from `site_i18n.json` only while its `zh_sha` still matches the `SITE_SOURCES.md` row; otherwise the export prints the untranslated sites, and those cards show a "translation pending" note instead of Chinese text).

The pages carry the main site's language switcher (English / 中文 / 日本語), `hreflang` en / zh / ja + `x-default` (English) and per-language canonical URLs; `docs/sitemap.xml` lists all three with the same alternates. Because the main site's Chinese and Japanese menus link `/model-monitor/`, the English page forwards same-site visitors whose referrer path is `/cn` or `/cn/...` (or `/ja`...) to the matching page; referrers under `/model-monitor/` never redirect, so switching back to English does not loop.

They share UI with the main site <https://redreamality.com/>: the same top nav and footer per language (absolute `/`, `/cn/`, `/ja/` paths, so they only work when served under redreamality.com), self-hosted Sora/Inter/JetBrains Mono in `docs/fonts/`, and the same theme contract (`localStorage` key `theme`, `<html class="dark">`), so the light/dark choice stays in sync between the two. Every external link is routed through the language's `/go/?to=<encoded url>` (`/cn/go/`, `/ja/go/`) with `rel="noopener noreferrer nofollow"`. When the main site's header or footer changes, update `site/page.html` and the tables in `tools/build_pages.py`.

```bash
python3 export_showcase.py          # refresh docs/data.json from the live monitor
python3 -m http.server -d docs 8000 # preview at http://localhost:8000
git add docs && git commit -m "Refresh showcase data" && git push
```

### Automatic deployment

After every polling cycle, `monitor.py` calls `deploy_showcase.maybe_deploy()`. It regenerates `docs/data.json` when the cycle found new items (`new > 0`), when the last successful deploy is older than 6 hours (refreshes health / last poll time), or when local commits are still unpushed. It commits **only** `docs/data.json`, and only if the content really changed versus `HEAD` (pure timestamp fields `generated_at` / `overview.last_poll_at` ignored), except that a cycle with new items always commits and pushes if the file differs at all. A rejected push triggers one `git pull --rebase --autostash origin main` and one retry. Every git network command has a 90 s timeout, a lock prevents concurrent deploys, and any failure is only logged — the monitor never crashes because of deployment. The result is recorded in `data/deploy_status.json`, mirrored as `showcase_deploy` in `data/status.json`, and printed by `python3 check.py --health` (a failed deploy, or no successful deploy for over 7 hours, marks health as PROBLEM).

The export only contains public fields (source names/URLs, item titles/links/timestamps, health booleans) — never errors, paths, or PIDs.
