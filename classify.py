"""Vendor / open-vs-closed / use-case labels for the showcase export (read-time only, no fetching).

Everything here is derived from fields the monitor already stores: the source the row came from,
the repo owner in its URL, the title, and the Hugging Face pipeline tag kept in items.summary.
Nothing is guessed from a model name alone: when a label cannot be established it is left
"unknown" / empty so the page can say so.
"""
import re

# ── vendors ──────────────────────────────────────────────────────────────────────────────
VENDOR_NAME = {
    "openai": "OpenAI", "anthropic": "Anthropic", "google": "Google", "meta": "Meta", "xai": "xAI",
    "mistral": "Mistral AI", "deepseek": "DeepSeek", "qwen": "Qwen", "moonshot": "Moonshot / Kimi",
    "minimax": "MiniMax", "zai": "Z.ai", "microsoft": "Microsoft", "nvidia": "NVIDIA", "ibm": "IBM",
    "ai2": "Ai2", "cohere": "Cohere", "tencent": "Tencent", "stepfun": "StepFun", "xiaomi": "Xiaomi",
    "inclusionai": "inclusionAI", "lgai": "LG AI Research", "openbmb": "OpenBMB", "bfl": "Black Forest Labs",
    "stability": "Stability AI", "wan": "Wan", "lightricks": "Lightricks", "bytedance": "ByteDance",
    "kling": "Kling", "skywork": "Skywork", "thinkingmachines": "Thinking Machines", "kakao": "Kakao",
    "zyphra": "Zyphra", "runway": "Runway", "luma": "Luma AI", "pika": "Pika", "huggingface": "Hugging Face",
    "other": "Other",
}
# source id -> vendor (official channels and per-org sources)
SOURCE_VENDOR = {
    "openai_news": "openai", "chatgpt_release_notes": "openai",
    "anthropic_news": "anthropic", "anthropic_research": "anthropic", "claude_platform_release_feed": "anthropic",
    "deepmind_blog": "google", "google_ai_blog": "google", "google_gemini_blog": "google",
    "google_developers_blog": "google", "google_research_blog": "google", "gemini_api_changelog": "google",
    "gemini_app_release_notes": "google", "deepmind_site": "google",
    "xai_news": "xai", "xai_docs_release_notes": "xai", "meta_ai_blog": "meta",
    "mistral_news": "mistral", "mistral_release_notes": "mistral",
    "deepseek_news": "deepseek", "deepseek_updates": "deepseek",
    "moonshot_blog": "moonshot", "kimi_blog": "moonshot",
    "minimax_news": "minimax", "minimax_api_release_notes": "minimax",
    "qwen_research_rss": "qwen", "hf_blog": "huggingface",
    "runway_news": "runway", "runway_research": "runway", "bfl_blog": "bfl",
    "luma_news": "luma", "luma_changelog": "luma", "luma_models": "luma",
    "stability_news": "stability", "pika_blog": "pika", "pika_models": "pika",
    "kling_blog": "kling", "kling_release_notes": "kling",
    "gh_openai_gpt-oss": "openai", "gh_google-deepmind_gemma": "google", "gh_meta-llama_llama-models": "meta",
    "gh_deepseek-ai_deepseek-v3": "deepseek", "gh_deepseek-ai_deepseek-r1": "deepseek",
    "gh_lightricks_ltx-video": "lightricks", "gh_tencent-hunyuan_hunyuanvideo": "tencent",
    "gh_zai-org_cogvideo": "zai",
}
# HF organisation / GitHub owner (lower-case) -> vendor. Anything not listed is an individual or small
# account and goes to "other"; it is never attributed to a lab.
OWNER_VENDOR = {
    "openai": "openai", "anthropics": "anthropic", "google": "google", "google-deepmind": "google", "google-gemini": "google",
    "meta-llama": "meta", "facebook": "meta", "facebookresearch": "meta", "mistralai": "mistral",
    "deepseek-ai": "deepseek", "qwen": "qwen", "qwenlm": "qwen", "moonshotai": "moonshot", "zai-org": "zai",
    "xai-org": "xai", "minimaxai": "minimax", "minimax-ai": "minimax", "microsoft": "microsoft", "nvidia": "nvidia",
    "ibm-granite": "ibm", "allenai": "ai2", "coherelabs": "cohere", "tencent": "tencent", "tencent-hunyuan": "tencent",
    "stepfun-ai": "stepfun", "xiaomimimo": "xiaomi", "inclusionai": "inclusionai", "lgai-exaone": "lgai",
    "openbmb": "openbmb", "black-forest-labs": "bfl", "stabilityai": "stability", "stability-ai": "stability",
    "wan-ai": "wan", "wan-video": "wan", "lightricks": "lightricks", "bytedance": "bytedance", "bytedance-seed": "bytedance",
    "kwai-kolors": "kling", "skywork": "skywork", "thinkingmachines": "thinkingmachines", "kakaocorp": "kakao",
    "zyphra": "zyphra",
}


def owner_of(url):
    m = re.match(r"https://(?:huggingface\.co|github\.com)/([^/]+)/", url or "")
    return m.group(1) if m else None


def vendor_of(source_id, category, url):
    """-> (vendor id, owner or None). owner is only set for rows that land in 'other'."""
    if source_id in SOURCE_VENDOR:
        return SOURCE_VENDOR[source_id], None
    own = owner_of(url)
    if own and own.lower() in OWNER_VENDOR:
        return OWNER_VENDOR[own.lower()], None
    return "other", own


# ── channel ──────────────────────────────────────────────────────────────────────────────
def channel_of(category):
    return {"llm": "official", "media": "official", "hf_org": "hf_org", "hf_trending": "hf_trending"}.get(category, "github")


# ── open / closed ────────────────────────────────────────────────────────────────────────
# Official-channel posts: a vendor that ships only through its own site/API is closed; for vendors
# that ship both, a post is only labelled when the title itself names a family whose status is known.
CLOSED_ONLY = {"openai", "anthropic", "xai", "runway", "luma", "pika", "kling"}
OPEN_TITLE = re.compile(r"(?i)\bgpt-oss\b|gemma|\bllama\b|\bopen model|open[- ]?source|open[- ]?weight|\u5f00\u6e90|\u30aa\u30fc\u30d7\u30f3\u30bd\u30fc\u30b9")
CLOSED_TITLE = re.compile(r"(?i)\bgemini\b|\bveo\b|\bimagen\b|nano banana|\blyria\b|\bflow\b|\bgenie\b")


def open_status(vendor, channel, category, title, scenes):
    if channel in ("hf_org", "hf_trending"):
        return "open"                                   # model repos on Hugging Face ship weights
    if channel == "github":
        if category == "github_release":
            return "open"
        return "open" if scenes else "unknown"          # lab/hot repos: open only when it is a model-type project
    if OPEN_TITLE.search(title):
        return "open"
    if vendor in CLOSED_ONLY:
        return "closed"
    if CLOSED_TITLE.search(title) and not re.search(r"(?i)gemma", title):
        return "closed"
    return "unknown"


# ── use cases ────────────────────────────────────────────────────────────────────────────
SCENES = ["chat", "agent", "video", "image", "audio", "code", "spatial"]
PIPE = {
    "chat": ("text-generation", "image-text-to-text", "text2text-generation", "question-answering", "conversational",
             "any-to-any", "video-text-to-text", "visual-question-answering", "document-question-answering", "fill-mask"),
    "image": ("text-to-image", "image-to-image", "unconditional-image-generation", "image-super-resolution"),
    "video": ("text-to-video", "image-to-video", "video-to-video"),
    "audio": ("audio-to-audio", "text-to-speech", "automatic-speech-recognition", "text-to-audio", "audio-classification",
              "voice-activity-detection", "audio-text-to-text"),
    "spatial": ("image-segmentation", "depth-estimation", "object-detection", "image-to-3d", "text-to-3d", "keypoint-detection",
                "mask-generation", "image-feature-extraction", "video-classification", "image-classification",
                "zero-shot-object-detection", "zero-shot-image-classification", "robotics", "reinforcement-learning",
                "image-text-to-3d", "point-cloud"),
}
PIPE2 = {p: s for s, ps in PIPE.items() for p in ps}
KW = {
    "code": r"(?i)\bcode(r|x|stral)?\b|devstral|\bcoding\b|-code\b|swe-?bench",
    "agent": r"(?i)\bagents?\b|agentic|computer[- ]use|\bcua\b|operator\b",
    "video": r"(?i)\bvideo|\bveo\b|\bkling\b|\bpika\b|\bsora\b|\bltx\b|hunyuanvideo|cogvideo|framepack|upscal|\bpan\d|\bwan\d?|animat|text-to-video|image-to-video|temporal",
    "image": r"(?i)\bimages?\b|nano banana|\bimagen\b|\bflux\b|kolors|stable diffusion|\bsd ?\d|\bsvg\b|snapref|\bkrea\b|diffusion|text-to-image|\bt2i\b|photo|inpaint|illustrat|anime",
    "audio": r"(?i)\bvoice|\baudio|speech|\bmusic|\btts\b|\basr\b|whisper|\blyria\b|\bsong|\bsound|realtime[0-9-]|\bfish ?audio|-music|\bsinging",
    "spatial": r"(?i)\b3d\b|direct3d|\bscene|egohand|\bego\b|\bmoge|\bdepth|world[- ]model|\bspatial|point[- ]?cloud|surround|\bslam\b|segment|\bnerf\b|gaussian|\blidar|\bpose\b|\bhand\b|robot|embodied|\bgenie\b",
    "chat": r"(?i)\bgpt|\bgemini\b|\bclaude\b|\bllama|deepseek|\bqwen|mistral|\bgrok\b|\bkimi\b|minimax-m|\bglm|nemotron|\bllm|\bchat|language model|reasoning|instruct|\bphi-?\d|\bgranite|\bolmo|\bsmol|\bcommand\b|exaone|\bmimo\b|\bernie|\bastra\b|thinker|-flash\b|-mini\b|\bmoe\b",
}
KWC = {k: re.compile(v) for k, v in KW.items()}
# release-note / changelog channels of chat products: the whole feed is about the language models
SOURCE_SCENE = {
    "chatgpt_release_notes": ["chat"], "claude_platform_release_feed": ["chat"], "gemini_api_changelog": ["chat"],
    "gemini_app_release_notes": ["chat"], "xai_docs_release_notes": ["chat"], "mistral_release_notes": ["chat"],
    "deepseek_updates": ["chat"], "minimax_api_release_notes": [],
    "kling_blog": ["video"], "kling_release_notes": ["video"], "pika_blog": ["video"], "pika_models": ["video"],
    "bfl_blog": ["image"], "stability_news": ["image"],
    "runway_news": ["video"], "runway_research": ["video"], "luma_news": ["video"], "luma_changelog": ["video"], "luma_models": ["video"],
}


def pipeline_of(summary):
    m = re.search(r"pipeline=([\w-]+)", summary or "")
    return m.group(1) if m and m.group(1) != "None" else None


def scenes_of(source_id, category, title, summary):
    out = []

    def add(s):
        if s not in out:
            out.append(s)
    pipe = pipeline_of(summary)
    if pipe and pipe in PIPE2:
        add(PIPE2[pipe])
    for s in SOURCE_SCENE.get(source_id, []):
        add(s)
    t = title or ""
    for k in ("code", "agent", "video", "image", "audio", "spatial"):
        if KWC[k].search(t):
            add(k)
    # brand words only mean "language model" for model/feed rows; a GitHub repo that merely mentions
    # ChatGPT or Qwen (SDKs, benchmarks, tooling) stays unclassified
    if category in ("github_new_repos", "github_hot"):
        return [s for s in SCENES if s in out]
    if not out and KWC["chat"].search(t):
        add("chat")
    return [s for s in SCENES if s in out]


def classify(source_id, category, title, url, summary):
    vendor, owner = vendor_of(source_id, category, url)
    ch = channel_of(category)
    sc = scenes_of(source_id, category, title, summary)
    d = {"vendor": vendor, "channel": ch, "open": open_status(vendor, ch, category, title or "", sc), "scenes": sc}
    if owner:
        d["owner"] = owner
    return d
