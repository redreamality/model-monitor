"""Shared read-time filters for the model monitor: noise filtering + family de-duplication.

Used by export_showcase.py (public page) and check.py --new (patrol reports) so both
show the same cleaned view. monitor.py keeps collecting raw rows; cleaning happens at
read time so rules can change without losing history.
"""
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

WINDOW_DAYS = 14

NOISE_TITLE = re.compile(r"^(announcements?|features?|security|news|products?|research|company|policy|customers?|events?)$", re.I)
NOISE_PRE = re.compile(r"(?i)(nightly|alpha|-rc\d*|\brc\d+|\bbeta\b|\.dev\d*|preview\.\d)")
# HF derivatives that are not new models: LoRA/adapters/merges/ComfyUI repacks/uncensored finetunes
HF_DERIV = re.compile(r"(?i)(lora|adapter|\bmerge|[-_/]comfy|comfyui|ncnn|patches|style-transfer|abliterated|uncensored|nsfw|erosmax|sulphur)")
# GitHub repos from labs that are tooling/demos/docs rather than models
GH_TOOLING = re.compile(r"(?i)(mcp|sdk|plugin|demo|[-_.]cli\b|toolkit|cookbook|examples?|template|docs?\b|formal-papers|traces|skill|agent|bench|eval|\.gl$)")

# Showcase-only: lab blog / media-news posts must look like a model/product release, not marketing or how-to
BLOG_ALLOW = re.compile(r"(?i)(introducing|launch|releas|announc|unveil|new model|now available|\bmeet\b|\bwelcome\b|debut|open-?source|"
                        r"\bv?\d+(\.\d+)+\b|\b(gpt|claude|gemini|gemma|grok|llama|qwen|deepseek|mistral|kimi|glm|veo|sora|imagen|flux|kling|"
                        r"seedance|seedream|hailuo|wan|ltx|hunyuan|pika|nano banana)[- ]?v?\d)")
BLOG_DENY = re.compile(r"(?i)(trial|pricing|\bcosts?\b|\bplans\b|how .{0,40}\b(used|use|uses)\b|trends|\btips\b|funding|\bbacks?\b|course|customer|case study|congestion|"
                       r"prompts to try|\bvs\b|compare|\d+ ways|apps in|connected apps|planning|\beval\b|recall-eval|benchmark|\bapi\b|\bsdk\b|recap|roundup|latest ai news)")

# trailing name tokens that denote a size/variant of one model family
_VARIANT = re.compile(
    r"^(\d+(\.\d+)?[bmk]|a\d+(\.\d+)?b|e\d+b|it|instruct|base|chat|normal|vit[a-z]?|nano|mini|small|medium|"
    r"mediumplus|large|tiny|flash|turbo|dev|pro|lite|xl|xs|min|max|encoder|\d{4})$")


def canon_url(u):
    if not u:
        return ""
    p = urlsplit(u.strip())
    return (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


# parameter-size tokens (2B, 0.8B, 300M, A3B, E4B ...), which may sit in the middle of a name
_SIZE = re.compile(r"^(\d+(\.\d+)?[bmk]|a\d+(\.\d+)?b|e\d+b)$")
# extra trailing variant tokens: training stages, runtime repacks, extra-tiny sizes,
# and merge-recipe labels such as UniMerge "...-DomainMix-16in1" / "...-General-10in1"
_VARIANT_EXTRA = re.compile(r"^(stage\d+|vllm|xtiny|domainmix|general|\d+in\d+)$")


def _is_variant(tok):
    return bool(_VARIANT.match(tok) or _VARIANT_EXTRA.match(tok))


def hf_family(model_id):
    """Family key of an HF repo: org + name with size tokens removed wherever they appear and
    trailing variant tokens stripped, so e.g. UniMerge-Qwen3.5-{2B,4B,9B}-{DomainMix-16in1,General-10in1}
    all map to inclusionai/unimerge-qwen3.5. Non-variant words after a size (e.g. "Vision",
    "Embedding", "TTS") are kept, so distinct model lines stay separate."""
    org, _, name = model_id.partition("/")
    toks = re.split(r"[-_]", name.lower())
    kept = [t for t in toks if not _SIZE.match(t)]
    toks = kept or toks          # a name made only of size tokens keeps them
    while len(toks) > 1 and _is_variant(toks[-1]):
        toks.pop()
    return org.lower() + "/" + "-".join(toks)


# Official blogs that mix model announcements with SEO/how-to content: always require a release-looking title
STRICT_SOURCES = {"kling_blog", "luma_news"}


def noise_reason(it, strict=False):
    """Why an item is noise (short reason code), or None if it is kept. Same rules as is_noise."""
    title = " ".join((it.get("title") or "").split())
    cat = it.get("category")
    if len(title) < 8 or NOISE_TITLE.match(title):
        return "nav"          # section headings / empty titles scraped from index pages
    if NOISE_PRE.search(title):
        return "prerelease"   # nightly / alpha / beta / rc builds
    strict = strict or it.get("source_id") in STRICT_SOURCES
    if strict and cat in ("llm", "media") and (BLOG_DENY.search(title) or not BLOG_ALLOW.search(title)):
        return "blog"         # marketing / how-to / SEO posts, not a release
    if cat in ("hf_org", "hf_trending") and HF_DERIV.search(title):
        return "derivative"   # LoRA / adapter / merge / repack / uncensored finetune
    if cat == "github_new_repos" and GH_TOOLING.search(title.split(" - ")[0]):
        return "tooling"      # SDK / demo / docs repos
    return None


def is_noise(it, strict=False):
    """it: dict with category, title, url. strict=True (showcase only) also drops non-release blog posts."""
    return noise_reason(it, strict) is not None


MODEL_NAME = re.compile(r"(?i)\b(gpt|claude|gemini|gemma|grok|llama|qwen|deepseek|mistral|kimi|glm|veo|sora|imagen|flux|kling|seedance|seedream|hailuo|wan|ltx|hunyuan|pika|nano banana)[- ]?v?(\d+(?:\.\d+)*)")


def keys(it):
    k = {"u:" + canon_url(it.get("url")), "t:" + norm_title(it.get("title"))}
    cat = it.get("category")
    if cat in ("llm", "media"):
        m = MODEL_NAME.search(it.get("title") or "")
        if m:
            k.add("m:" + m.group(1).lower() + m.group(2))
    if cat in ("hf_org", "hf_trending"):
        k.add("hf:" + hf_family(it["title"]))
    elif cat == "github_release":
        k.add("rel:" + it["source_id"])
    elif cat in ("github_new_repos", "github_hot"):
        k.add("gh:" + norm_title(it["title"].split(" - ")[0]))
    return k


def _ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:
        return None


def dedupe(items, ts_key="ts", window_days=WINDOW_DAYS):
    """Collapse near-duplicates. items: dicts with title/url/category/source_id/<ts_key>.
    Returns kept items (newest of each group first-seen order = newest first) with
    'variants': [titles of collapsed items]."""
    items = sorted(items, key=lambda i: i.get(ts_key) or "", reverse=True)
    index, out = {}, []
    for it in items:
        ks = keys(it)
        t = _ts(it.get(ts_key))
        host = None
        for k in ks:
            g = index.get(k)
            if g is None:
                continue
            gt = _ts(g.get(ts_key))
            if t is None or gt is None or abs((gt - t).days) <= window_days:
                host = g
                break
        if host is not None:
            if it["title"] != host["title"] and it["title"] not in host["variants"]:
                host["variants"].append(it["title"])
            host["members"].append(it)
            for k in ks:
                index.setdefault(k, host)
            continue
        it = dict(it, variants=[])
        it["members"] = [dict(it)]
        out.append(it)
        for k in ks:
            index.setdefault(k, it)
    return out
