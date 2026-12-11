import base64
import contextlib
import datetime
import html
import io
import json
import math
import mimetypes
import re
import statistics
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from zoneinfo import ZoneInfo
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types


def render_live_clock(tz_name: str, label: str = "🕒 Ora", height: int = 34, clock_id: str | None = None) -> None:
    resolved_tz = (tz_name or "Europe/Rome").strip()
    safe_tz = json.dumps(resolved_tz)
    safe_label = html.escape(label)
    dom_id = re.sub(r"[^a-zA-Z0-9_-]", "_", clock_id or f"live-clock-{resolved_tz}")
    components.html(
        f"""
        <div style="
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            font-size: 0.76rem;
            font-weight: 500;
            color: #8ab4f8;
            background-color: #282a2c;
            border: 1px solid #8ab4f8;
            border-radius: 999px;
            padding: 0.22rem 0.7rem;
            line-height: 1.2;
            white-space: nowrap;
        ">
            <span>{safe_label}:</span>
            <span id="{dom_id}">--/--/---- --:--:--</span>
        </div>
        <script>
        (function() {{
            const tz = {safe_tz};
            const el = document.getElementById("{dom_id}");
            function tick() {{
                const now = new Date();
                try {{
                    const parts = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: tz,
                        day: "2-digit",
                        month: "2-digit",
                        year: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                        hour12: false
                    }}).formatToParts(now);
                    const map = Object.fromEntries(parts.map(p => [p.type, p.value]));
                    el.textContent = `${{map.day}}/${{map.month}}/${{map.year}} ${{map.hour}}:${{map.minute}}:${{map.second}}`;
                }} catch (e) {{
                    el.textContent = now.toLocaleString("it-IT");
                }}
            }}
            tick();
            setInterval(tick, 1000);
        }})();
        </script>
        """,
        height=height,
    )


def thinking_dots_html(status_text: str = "Sto pensando...") -> str:
    safe_status = html.escape(status_text)
    return f"""
    <div class="gem-thinking-pill">
        <span class="gem-thinking-label">{safe_status}</span>
        <span class="gem-white-dots" aria-hidden="true">
            <span></span><span></span><span></span>
        </span>
    </div>
    """


BASE_DIR = Path(__file__).resolve().parent

FAMOUS_APP_LINKS = [
    ("Gemini Web", "https://gemini.google.com"),
    ("ChatGPT", "https://chatgpt.com"),
    ("Suno AI (Canzoni)", "https://suno.com"),
    ("ElevenLabs Music", "https://elevenlabs.io"),
    ("Perplexity", "https://www.perplexity.ai"),
    ("Grok", "https://grok.com"),
    ("WhatsApp Web", "https://web.whatsapp.com"),
    ("Claude", "https://claude.ai"),
    ("Copilot", "https://copilot.microsoft.com"),
    ("Google AI Studio", "https://aistudio.google.com"),
    ("OpenRouter Free", "https://openrouter.ai/collections/free-models"),
    ("Groq Console", "https://console.groq.com"),
    ("Hugging Face", "https://huggingface.co"),
    ("GitHub", "https://github.com"),
    ("YouTube", "https://www.youtube.com"),
]

AI_MUSIC_PLATFORMS = [
    {
        "name": "Suno (v6)",
        "url": "https://suno.com",
        "badge": "Top Canzoni Complete & Voce",
        "desc": "Genera brani completi con voce, testi, struttura e editing per sezioni; ottimo per pop, rap, rock, elettronica e colonne sonore.",
    },
    {
        "name": "ElevenLabs Music (v2.5 / ElevenMusic)",
        "url": "https://elevenlabs.io",
        "badge": "Qualità Audio & Controllo",
        "desc": "Ideale per tracce curate, vocali espressivi e brani strutturati fino a diversi minuti con controllo su stile e arrangiamento.",
    },
    {
        "name": "MiniMax Music 3.0",
        "url": "https://www.minimax.io",
        "badge": "Brani Lunghi & Open Weights",
        "desc": "Modello musicale moderno capace di generare brani completi con coerenza melodica e vocale.",
    },
    {
        "name": "Mureka (V9.5)",
        "url": "https://www.mureka.ai",
        "badge": "Lyrics-First Songwriting",
        "desc": "Molto forte quando parti da testi già scritti con controllo su strofe, ritornello, stile vocale e mood.",
    },
    {
        "name": "Stable Audio",
        "url": "https://stableaudio.com",
        "badge": "Basi Strumentali & Beat",
        "desc": "Ottimo per basi strumentali, loop, ambient, elettronica e sottofondi per video, reel o giochi.",
    },
    {
        "name": "Udio",
        "url": "https://www.udio.com",
        "badge": "Arrangiamenti & Remix",
        "desc": "Forte su dettagli sonori, estensione tracce e sperimentazione di stili e arrangiamenti.",
    },
]

COUNTRY_TIMEZONES = {
    "Italia": "Europe/Rome",
    "Regno Unito": "Europe/London",
    "Germania": "Europe/Berlin",
    "Francia": "Europe/Paris",
    "Spagna": "Europe/Madrid",
    "Svizzera": "Europe/Zurich",
    "Stati Uniti (New York)": "America/New_York",
    "Stati Uniti (Los Angeles)": "America/Los_Angeles",
    "Giappone": "Asia/Tokyo",
    "Brasile": "America/Sao_Paulo",
    "Altro / Custom": "Europe/Rome",
}

TIMEZONES = {
    "Europe/Rome (Italia)": "Europe/Rome",
    "UTC": "UTC",
    "Europe/London": "Europe/London",
    "Europe/Berlin": "Europe/Berlin",
    "Europe/Paris": "Europe/Paris",
    "Europe/Madrid": "Europe/Madrid",
    "Europe/Zurich": "Europe/Zurich",
    "America/New_York": "America/New_York",
    "America/Los_Angeles": "America/Los_Angeles",
    "America/Sao_Paulo": "America/Sao_Paulo",
    "Asia/Tokyo": "Asia/Tokyo",
}

LANGUAGE_WIKI_CODES = {
    "Italian": "it",
    "English": "en",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Portuguese": "pt",
    "Japanese": "ja",
    "Korean": "ko",
    "Arabic": "ar",
    "Russian": "ru",
    "Chinese": "zh",
}

IMAGE_MODELS = {
    "Nano Banana 3 (Default / Fast)": "gemini-nano-banana-3",
    "Gemini 2.5 Flash Image": "gemini-2.5-flash-image",
    "Nano Banana 2.1": "gemini-nano-banana-2.1",
    "Nano Banana 2": "gemini-3.1-flash-image",
    "Nano Banana 2 Lite": "gemini-3.1-flash-lite-image",
    "Nano Banana Pro": "gemini-3-pro-image",
    "Imagen 4 Preview": "gemini-3-pro-image-preview",
    "Custom Image Model Slug": "image:custom",
}

IMAGE_MODEL_FALLBACK_ORDER = [
    "gemini-nano-banana-3",
    "gemini-2.5-flash-image",
    "gemini-nano-banana-2.1",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-3-pro-image",
    "gemini-3-pro-image-preview",
]

FREE_MODEL_FALLBACK_ORDER = [
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-4-neon",
    "gemini-4-carbon",
    "gemini-2.5-pro",
]

AI_MODELS = {
    "Auto // Gemini Free Router": "gemini-4-hydrogen",
    "Gemini // 4 Carbon": "gemini-4-carbon",
    "Gemini // 4 Carbon Thinking": "gemini-4-carbon",
    "Gemini // 4 Neon": "gemini-4-neon",
    "Gemini // 4 Hydrogen (Free Tier)": "gemini-4-hydrogen",
    "Gemini // 4 Hydrogen Thinking": "gemini-4-hydrogen",
    "Gemini // 3.8 Flash": "gemini-3.8-flash",
    "Gemini // 3.7 Flash (API Router)": "gemini-3.8-flash",
    "Gemini // 3.6 Flash": "gemini-3.6-flash",
    "Gemini // 3.5 Pro (API Router)": "gemini-3.1-pro-preview",
    "Gemini // 3.5 Flash (API Router)": "gemini-3.8-flash",
    "Gemini // 3.5 Flash-Lite": "gemini-3.5-flash-lite",
    "Gemini // 3.1 Pro Preview": "gemini-3.1-pro-preview",
    "Gemini // 3.1 Flash-Lite": "gemini-3.1-flash-lite",
    "Gemini // 2.5 Flash": "gemini-2.5-flash",
    "Gemini // 2.5 Flash-Lite": "gemini-2.5-flash-lite",
    "Gemini // 2.5 Pro": "gemini-2.5-pro",
    "Gemini // Custom Model Slug": "gemini:custom",
    "OpenRouter Free // Auto Router (openrouter/free)": "openrouter:openrouter/free",
    "OpenRouter Free // Baidu ERNIE 5.5 Flash Preview": "openrouter:baidu/ernie-5.5-flash-preview:free",
    "OpenRouter Free // InclusionAI Ling 3.2 Flash": "openrouter:inclusionai/ling-3.2-flash:free",
    "OpenRouter Free // NVIDIA Nemotron 3 Ultra": "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free",
    "OpenRouter Free // NVIDIA Nemotron 3.5 Super VL": "openrouter:nvidia/nemotron-3.5-super-vl:free",
    "OpenRouter Free // NVIDIA Nemotron 3.5 Lightning": "openrouter:nvidia/nemotron-3.5-lightning:free",
    "OpenRouter Free // NVIDIA Nemotron 3 Nano Omni": "openrouter:nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "OpenRouter Free // Google Gemma 4 31B": "openrouter:google/gemma-4-31b-it:free",
    "OpenRouter Free // Google Gemma 4 26B A4B": "openrouter:google/gemma-4-26b-a4b-it:free",
    "OpenRouter Free // Meta Muse Ember 1.1": "openrouter:meta/muse-ember-1.1:free",
    "OpenRouter Free // Liquid LFM3-1.7B": "openrouter:liquid/lfm-3-1.7b:free",
    "OpenRouter Free // Custom Slug (:free)": "openrouter:custom",
    "Groq // Llama 3.1 8B Instant": "groq:llama-3.1-8b-instant",
    "Groq // Llama 3.3 70B Versatile": "groq:llama-3.3-70b-versatile",
    "Groq // Llama 4 Scout 17B": "groq:meta-llama/llama-4-scout-17b-16e-instruct",
    "Groq // Meta Muse Spark Open": "groq:meta-models/muse-spark-open",
    "Groq // MiniMax M2.7": "groq:minimaxai/minimax-m2.7",
    "Groq // Qwen3.8 27B": "groq:qwen/qwen3.8-27b",
    "Groq // Qwen3 32B": "groq:qwen/qwen3-32b",
    "Groq // Kimi K2 Instruct": "groq:moonshotai/kimi-k2-instruct",
    "Groq // GPT-OSS 120B": "groq:openai/gpt-oss-120b",
    "Groq // GPT-OSS 20B": "groq:openai/gpt-oss-20b",
    "Groq // Custom Slug": "groq:custom",
    "Hugging Face // Custom Inference Slug": "openai_compat:hf",
    "Together // Custom Open-Source Slug": "openai_compat:together",
    "Mistral // Custom Slug": "openai_compat:mistral",
    "DeepSeek // Custom Slug": "openai_compat:deepseek",
    "Local Free // Ollama / LM Studio": "local:default",
}

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7",
}

LIVE_SEARCH_TRIGGER_WORDS = (
    "oggi", "adesso", "ora", "attuale", "attuali", "ultimo", "ultima", "ultimi", "ultime",
    "quotazione", "prezzo", "prezzi", "risultato", "risultati", "classifica", "notizie",
    "chi è", "chi sono", "dove si trova", "quando esce", "meteo", "borsa", "azioni",
    "bitcoin", "oro", "euro", "dollaro", "serie a", "champions", "partita", "partite",
    "presidente", "ministro", "legge", "decreto", "versione", "uscita", "rilascio",
    "2025", "2026", "2027", "news", "latest", "current", "today", "price", "who is",
)


def _is_safe_url(url: str) -> bool:
    if not url:
        return False
    parsed = urllib.parse.urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _normalize_intent_and_typos(text: str) -> str:
    raw = (text or "").strip()
    if not raw:
        return ""
    collapsed = " ".join(raw.split())
    de_stretched = re.sub(r"([A-Za-zÀ-ÿ])\1{2,}", r"\1\1", collapsed)
    if de_stretched != collapsed:
        return (
            f"{raw}\n\n"
            f"[INTENT & TYPO DECODER]: L'utente ha scritto con possibili refusi o lettere ripetute. "
            f"Interpretazione normalizzata: '{de_stretched}'. Comprendi l'intento reale senza correggere "
            f"in modo pedante i refusi e rispondi in modo diretto, preciso e senza errori."
        )
    return raw


def _should_trigger_web_search(user_text: str) -> bool:
    clean = " ".join((user_text or "").strip().lower().split())
    if not clean or len(clean) > 450:
        return False
    if "```" in clean or clean.startswith(("def ", "class ", "import ", "select ", "{", "[")):
        return False
    if any(w in clean for w in LIVE_SEARCH_TRIGGER_WORDS):
        return True
    if clean.endswith("?") and len(clean.split()) <= 14:
        analytical_starts = (
            "spiega", "come funziona", "perché", "calcola", "risolvi",
            "traduci", "scrivi", "crea", "riassumi",
        )
        if not clean.startswith(analytical_starts):
            return True
    return False


def _get_tz_name() -> str:
    tz_choice = st.session_state.get("timezone_choice", "Europe/Rome (Italia)")
    if tz_choice == "Custom":
        custom = (st.session_state.get("custom_timezone") or "").strip()
        return custom or "Europe/Rome"
    return TIMEZONES.get(tz_choice, "Europe/Rome")


def _now_in_tz(tz_name: str) -> datetime.datetime:
    try:
        return datetime.datetime.now(ZoneInfo(tz_name))
    except Exception:
        return datetime.datetime.now(ZoneInfo("Europe/Rome"))


def _now_local() -> datetime.datetime:
    return _now_in_tz(_get_tz_name())


def _now_italian() -> datetime.datetime:
    return _now_in_tz("Europe/Rome")


def _format_italian_dt(dt: datetime.datetime | None = None) -> str:
    target = dt if dt is not None else _now_italian()
    return target.strftime("%d/%m/%Y %H:%M:%S")


def _sync_timezone_with_country() -> None:
    country = st.session_state.get("origin_country", "Italia")
    mapped_tz = COUNTRY_TIMEZONES.get(country, "Europe/Rome")
    for label, tz_id in TIMEZONES.items():
        if tz_id == mapped_tz:
            st.session_state.timezone_choice = label
            return
    st.session_state.timezone_choice = "Custom"
    st.session_state.custom_timezone = mapped_tz


def _resolve_wiki_lang(language_choice: str, sample_text: str = "") -> str:
    if language_choice in LANGUAGE_WIKI_CODES:
        return LANGUAGE_WIKI_CODES[language_choice]
    lower = sample_text.lower()
    if any(ch in sample_text for ch in "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"):
        return "ja"
    if any(ch in sample_text for ch in "가나다라마바사아자차카타파하"):
        return "ko"
    if any("\u0600" <= ch <= "\u06ff" for ch in sample_text):
        return "ar"
    if any("\u0400" <= ch <= "\u04ff" for ch in sample_text):
        return "ru"
    if any("\u4e00" <= ch <= "\u9fff" for ch in sample_text):
        return "zh"
    if any(w in lower.split() for w in ["the", "and", "what", "who", "history", "of", "is"]):
        return "en"
    if any(w in lower.split() for w in ["el", "la", "los", "las", "qué", "historia", "de"]):
        return "es"
    if any(w in lower.split() for w in ["le", "la", "les", "quoi", "histoire", "des"]):
        return "fr"
    if any(w in lower.split() for w in ["der", "die", "das", "und", "geschichte", "von"]):
        return "de"
    return "it"


def _http_get_text(url: str, timeout: int = 3) -> str:
    if not _is_safe_url(url):
        raise ValueError("URL non valido o non sicuro.")
    req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        encoding = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(encoding, errors="replace")


def _http_get_json(url: str, extra_headers: dict | None = None, timeout: int = 3) -> dict:
    if not _is_safe_url(url):
        raise ValueError("URL non valido o non sicuro.")
    hdrs = {**DEFAULT_HEADERS, "Accept": "application/json"}
    if extra_headers:
        hdrs.update(extra_headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _http_post_json(url: str, payload: dict, extra_headers: dict | None = None, timeout: int = 4) -> dict:
    if not _is_safe_url(url):
        raise ValueError("URL non valido o non sicuro.")
    hdrs = {
        **DEFAULT_HEADERS,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if extra_headers:
        hdrs.update(extra_headers)
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _clean_html_text(raw_html: str) -> str:
    no_scripts = re.sub(
        r"<(script|style|noscript|nav|header|footer)[^>]*>.*?</\1>",
        " ",
        raw_html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    no_tags = re.sub(r"<[^>]+>", " ", no_scripts)
    unescaped = html.unescape(no_tags)
    return " ".join(unescaped.split())


def _search_external_api(query: str, lang: str = "it") -> list[dict]:
    api_key = (st.session_state.get("web_search_api_key") or "").strip()
    provider = st.session_state.get("web_search_provider", "Auto (Gratuito + API se inserita)")
    if not api_key:
        return []

    hits: list[dict] = []
    try:
        if provider == "Tavily" or api_key.startswith("tvly-"):
            data = _http_post_json(
                "[https://api.tavily.com/search](https://api.tavily.com/search)",
                {
                    "api_key": api_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": 4,
                    "include_answer": True,
                },
                timeout=4,
            )
            if data.get("answer"):
                hits.append({
                    "title": "Sintesi Tavily",
                    "uri": "",
                    "snippet": str(data["answer"])[:400],
                })
            for item in (data.get("results") or [])[:4]:
                hits.append({
                    "title": (item.get("title") or "Fonte Web")[:100],
                    "uri": item.get("url") or "",
                    "snippet": (item.get("content") or "")[:300],
                })
        elif provider == "Brave Search":
            q = urllib.parse.quote(query)
            data = _http_get_json(
                f"[https://api.search.brave.com/res/v1/web/search?q=](https://api.search.brave.com/res/v1/web/search?q=){q}&count=4",
                extra_headers={"X-Subscription-Token": api_key},
                timeout=3,
            )
            for item in ((data.get("web") or {}).get("results") or [])[:4]:
                hits.append({
                    "title": (item.get("title") or "Fonte Web")[:100],
                    "uri": item.get("url") or "",
                    "snippet": (item.get("description") or "")[:300],
                })
        elif provider == "Serper (Google)":
            data = _http_post_json(
                "[https://google.serper.dev/search](https://google.serper.dev/search)",
                {"q": query, "gl": "it" if lang == "it" else "us", "hl": lang, "num": 4},
                extra_headers={"X-API-KEY": api_key},
                timeout=4,
            )
            for item in (data.get("organic") or [])[:4]:
                hits.append({
                    "title": (item.get("title") or "Fonte Web")[:100],
                    "uri": item.get("link") or "",
                    "snippet": (item.get("snippet") or "")[:300],
                })
    except Exception:
        pass
    return hits


def _search_ddg_html(query: str, max_results: int = 4) -> list[dict]:
    results: list[dict] = []
    try:
        q = urllib.parse.quote(query)
        url = f"[https://html.duckduckgo.com/html/?q=](https://html.duckduckgo.com/html/?q=){q}"
        page = _http_get_text(url, timeout=3)
        blocks = re.findall(
            r'<div[^>]*class="[^"]*result__body[^"]*"[^>]*>(.*?)</div>\s*</div>',
            page,
            flags=re.DOTALL,
        )
        if not blocks:
            blocks = re.findall(
                r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*>.*?</a>.*?(?=<div[^>]*class="[^"]*result|$)',
                page,
                flags=re.DOTALL,
            )
        for blk in blocks[:max_results]:
            link_m = re.search(
                r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                blk,
                flags=re.DOTALL,
            )
            snip_m = re.search(
                r'<a[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>|<div[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</div>',
                blk,
                flags=re.DOTALL,
            )
            if link_m:
                raw_href = html.unescape(link_m.group(1))
                if "uddg=" in raw_href:
                    parsed_qs = urllib.parse.parse_qs(urllib.parse.urlparse(raw_href).query)
                    if parsed_qs.get("uddg"):
                        raw_href = parsed_qs["uddg"][0]
                title = _clean_html_text(link_m.group(2))
                snippet = _clean_html_text((snip_m.group(1) or snip_m.group(2) or "") if snip_m else "")
                if title or snippet:
                    results.append({"title": title[:100], "uri": raw_href, "snippet": snippet[:280]})
    except Exception:
        pass
    return results


@st.cache_data(ttl=300, show_spinner=False)
def search_wikipedia(query: str, lang: str = "it") -> dict:
    clean_q = " ".join((query or "").strip().split())
    if not clean_q:
        return {"ok": False, "error": "Inserisci un termine o argomento da cercare su Wikipedia."}

    safe_lang = re.sub(r"[^a-z-]", "", (lang or "it").lower()) or "it"
    encoded_title = urllib.parse.quote(clean_q.replace(" ", "_"), safe="")
    summary_url = f"https://{safe_lang}.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"

    try:
        data = _http_get_json(summary_url, timeout=3)
        if data.get("type") == "disambiguation" or not data.get("extract"):
            search_q = urllib.parse.quote(clean_q)
            search_url = (
                f"https://{safe_lang}.wikipedia.org/w/api.php"
                f"?action=query&list=search&srsearch={search_q}&format=json&srlimit=1"
            )
            s_data = _http_get_json(search_url, timeout=3)
            hits = s_data.get("query", {}).get("search", [])
            if hits:
                best_title = hits[0].get("title", clean_q)
                best_encoded = urllib.parse.quote(best_title.replace(" ", "_"), safe="")
                data = _http_get_json(
                    f"https://{safe_lang}.wikipedia.org/api/rest_v1/page/summary/{best_encoded}",
                    timeout=3,
                )

        extract = (data.get("extract") or "").strip()
        if not extract:
            return {"ok": False, "error": f"Nessun estratto trovato su {safe_lang}.wikipedia.org per '{clean_q}'."}

        thumb_url = ""
        if isinstance(data.get("thumbnail"), dict):
            thumb_url = data["thumbnail"].get("source") or ""

        page_url = ""
        if isinstance(data.get("content_urls"), dict):
            page_url = data.get("content_urls", {}).get("desktop", {}).get("page") or ""
        if not page_url:
            page_url = f"https://{safe_lang}.wikipedia.org/wiki/{urllib.parse.quote(data.get('title', clean_q).replace(' ', '_'))}"

        return {
            "ok": True,
            "lang": safe_lang,
            "title": data.get("title") or clean_q,
            "description": data.get("description") or "",
            "extract": extract,
            "url": page_url,
            "thumbnail": thumb_url,
        }
    except Exception as exc:
        return {"ok": False, "error": f"Errore Wikipedia ({safe_lang}): {exc}"}


@st.cache_data(ttl=240, show_spinner=False)
def _cached_public_web_bundle(clean_q: str, ddg_query: str, lang: str) -> tuple[list[dict], list[tuple[str, str, str]], dict]:
    def _task_ddg():
        return _search_ddg_html(ddg_query, max_results=4)

    def _task_news():
        try:
            rss_q = urllib.parse.quote(clean_q)
            hl = "it" if lang == "it" else "en-US"
            gl = "IT" if lang == "it" else "US"
            ceid = "IT:it" if lang == "it" else "US:en"
            rss_url = f"[https://news.google.com/rss/search?q=](https://news.google.com/rss/search?q=){rss_q}&hl={hl}&gl={gl}&ceid={ceid}"
            xml_text = _http_get_text(rss_url, timeout=3)
            items = re.findall(r"<item>(.*?)</item>", xml_text, re.DOTALL)[:3]
            out = []
            for itm in items:
                t_m = re.search(r"<title>(.*?)</title>", itm, re.DOTALL)
                l_m = re.search(r"<link>(.*?)</link>", itm, re.DOTALL)
                d_m = re.search(r"<pubDate>(.*?)</pubDate>", itm, re.DOTALL)
                if t_m:
                    clean_title = html.unescape(re.sub(r"<.*?>", "", t_m.group(1))).strip()
                    pub_date = d_m.group(1).strip() if d_m else ""
                    out.append((clean_title, pub_date, l_m.group(1).strip() if l_m else ""))
            return out
        except Exception:
            return []

    def _task_wiki():
        return search_wikipedia(clean_q, lang=lang)

    ddg_hits: list[dict] = []
    news_hits: list[tuple[str, str, str]] = []
    wiki_res: dict = {}

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_ddg = pool.submit(_task_ddg)
        f_news = pool.submit(_task_news)
        f_wiki = pool.submit(_task_wiki)
        for fut in as_completed([f_ddg, f_news, f_wiki]):
            try:
                res = fut.result(timeout=3.5)
                if fut is f_ddg:
                    ddg_hits = res or []
                elif fut is f_news:
                    news_hits = res or []
                elif fut is f_wiki:
                    wiki_res = res or {}
            except Exception:
                pass
    return ddg_hits, news_hits, wiki_res


def _fetch_web_snippets(query: str, lang: str = "it") -> tuple[str, list[dict]]:
    snippets: list[str] = []
    sources: list[dict] = []
    seen_uris: set[str] = set()

    def _add_source(title: str, uri: str) -> None:
        if _is_safe_url(uri) and uri not in seen_uris:
            seen_uris.add(uri)
            sources.append({"title": (title or uri)[:80], "uri": uri})

    clean_q = " ".join((query or "").strip().split())
    year_str = _now_local().strftime("%Y")
    q_low = clean_q.lower()
    ddg_query = f"{clean_q} {year_str}" if (any(w in q_low for w in LIVE_SEARCH_TRIGGER_WORDS) and year_str not in q_low) else clean_q

    api_hits = _search_external_api(clean_q, lang=lang)
    ddg_hits, news_hits, wiki_res = _cached_public_web_bundle(clean_q, ddg_query, lang)

    for h in api_hits:
        if h.get("snippet"):
            snippets.append(f"[Search - {h.get('title') or 'Web'}]: {h['snippet']}")
        _add_source(h.get("title") or "", h.get("uri") or "")

    for h in ddg_hits[:4]:
        if h.get("snippet"):
            snippets.append(f"[Web - {h.get('title') or 'Risultato'}]: {h['snippet']}")
        _add_source(h.get("title") or "", h.get("uri") or "")

    for clean_title, pub_date, link_uri in news_hits:
        snippets.append(f"[News {pub_date}]: {clean_title}")
        _add_source(clean_title[:70], link_uri)

    if wiki_res.get("ok"):
        snippets.append(f"[Wikipedia - {wiki_res['title']}]: {wiki_res['extract'][:600]}")
        _add_source(f"Wikipedia: {wiki_res['title']}", wiki_res["url"])

    return "\n".join(snippets).strip(), sources


def run_deep_research(
    client: genai.Client | None,
    model_id: str,
    topic: str,
    system_instruction: str,
) -> dict:
    clean_topic = " ".join((topic or "").strip().split())
    year_str = _now_local().strftime("%Y")
    sub_queries = [
        clean_topic,
        f"{clean_topic} ultimi aggiornamenti {year_str}",
        f"{clean_topic} pro contro analisi dati",
    ]
    all_snippets: list[str] = []
    all_sources: list[dict] = []
    seen_uris: set[str] = set()

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(_fetch_web_snippets, sq, "it") for sq in sub_queries]
        for fut in as_completed(futures):
            try:
                snip, srcs = fut.result(timeout=4.5)
                if snip:
                    all_snippets.append(snip)
                for s in srcs:
                    u = s.get("uri", "")
                    if u and u not in seen_uris:
                        seen_uris.add(u)
                        all_sources.append(s)
            except Exception:
                pass

    combined_context = "\n\n".join(all_snippets)[:6500]
    research_prompt = (
        f"Esegui una DEEP RESEARCH completa, ben strutturata e verificata sull'argomento: '{clean_topic}'.\n"
        f"Data odierna: {_now_local().strftime('%Y-%m-%d')}.\n"
        f"Fonti e dati raccolti da query multiple:\n{combined_context}\n\n"
        "Struttura il report in:\n"
        "1. **Sintesi Esecutiva** (i punti chiave in 4-5 righe)\n"
        "2. **Analisi Approfondita & Dati Rilevanti**\n"
        "3. **Pro, Contro & Rischi / Limiti**\n"
        "4. **Conclusioni Operative**"
    )
    report = _call_text_with_fallback(
        client=client,
        model_id=model_id,
        contents=research_prompt,
        system_instruction=system_instruction,
        temperature=0.25,
    )
    return {
        "topic": clean_topic,
        "sub_queries": sub_queries,
        "report": report or "Nessun report generato.",
        "sources": all_sources,
        "time": _format_italian_dt(),
    }


def run_python_sandbox(code_str: str) -> dict:
    blocked_tokens = (
        "import os", "import sys", "import subprocess", "import shutil",
        "import socket", "import pathlib", "open(", "eval(", "exec(",
        "__import__", "builtins", "globals(", "locals(",
    )
    lowered = code_str.lower()
    for tok in blocked_tokens:
        if tok in lowered:
            return {
                "ok": False,
                "stdout": "",
                "error": f"Istruzione non consentita nella sandbox sicura: `{tok}`",
                "result": None,
            }

    safe_builtins = {
        "abs": abs, "all": all, "any": any, "bin": bin, "bool": bool,
        "chr": chr, "dict": dict, "divmod": divmod, "enumerate": enumerate,
        "filter": filter, "float": float, "format": format, "hex": hex,
        "int": int, "isinstance": isinstance, "len": len, "list": list,
        "map": map, "max": max, "min": min, "oct": oct, "ord": ord,
        "pow": pow, "print": print, "range": range, "repr": repr,
        "reversed": reversed, "round": round, "set": set, "sorted": sorted,
        "str": str, "sum": sum, "tuple": tuple, "zip": zip,
    }
    env: dict = {
        "__builtins__": safe_builtins,
        "math": math,
        "statistics": statistics,
        "json": json,
        "re": re,
        "datetime": datetime,
        "result": None,
        "chart_data": None,
    }
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(code_str, env, env)
        return {
            "ok": True,
            "stdout": buf.getvalue().strip(),
            "error": "",
            "result": env.get("result"),
            "chart_data": env.get("chart_data"),
        }
    except Exception as exc:
        return {
            "ok": False,
            "stdout": buf.getvalue().strip(),
            "error": f"{type(exc).__name__}: {exc}",
            "result": None,
            "chart_data": None,
        }


def build_downloadable_artifact(
    title: str,
    body_text: str,
    fmt: str,
) -> tuple[bytes, str, str]:
    safe_base = re.sub(r"[^a-zA-Z0-9_-]+", "_", (title or "documento").strip()).strip("_") or "documento"
    fmt_up = fmt.upper()

    if fmt_up == "TXT":
        return body_text.encode("utf-8"), f"{safe_base}.txt", "text/plain"

    if fmt_up == "MD":
        md_content = f"# {title}\n\n{body_text}"
        return md_content.encode("utf-8"), f"{safe_base}.md", "text/markdown"

    if fmt_up == "HTML":
        html_doc = f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 820px; margin: 40px auto; padding: 0 20px; line-height: 1.6; color: #1f2328; }}
h1 {{ color: #1a73e8; border-bottom: 1px solid #d0d7de; padding-bottom: 8px; }}
pre {{ background: #f6f8fa; padding: 14px; border-radius: 8px; overflow-x: auto; }}
</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
<div>{html.escape(body_text).replace(chr(10), '<br>')}</div>
</body>
</html>"""
        return html_doc.encode("utf-8"), f"{safe_base}.html", "text/html"

    if fmt_up == "CSV":
        lines = [line.strip() for line in body_text.splitlines() if line.strip()]
        csv_rows = []
        for ln in lines:
            if "|" in ln:
                cells = [c.strip() for c in ln.strip("|").split("|")]
                if all(set(c) <= {"-", ":"} for c in cells):
                    continue
                csv_rows.append(",".join(f'"{c.replace(chr(34), chr(34)*2)}"' for c in cells))
            else:
                csv_rows.append(f'"{ln.replace(chr(34), chr(34)*2)}"')
        return "\n".join(csv_rows).encode("utf-8-sig"), f"{safe_base}.csv", "text/csv"

    if fmt_up == "DOCX":
        try:
            from docx import Document
            doc = Document()
            doc.add_heading(title or "Documento", level=1)
            for para in body_text.splitlines():
                if para.strip():
                    doc.add_paragraph(para)
            bio = io.BytesIO()
            doc.save(bio)
            return bio.getvalue(), f"{safe_base}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        except Exception:
            rtf_escaped = body_text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\par\n")
            rtf = f"{{\\rtf1\\ansi\\deff0 {{\\b {title}}}\\par\\par {rtf_escaped}}}"
            return rtf.encode("utf-8"), f"{safe_base}.rtf", "application/rtf"

    if fmt_up == "PDF":
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            bio = io.BytesIO()
            c = canvas.Canvas(bio, pagesize=A4)
            width, height = A4
            y = height - 50
            c.setFont("Helvetica-Bold", 14)
            c.drawString(45, y, (title or "Documento")[:85])
            y -= 28
            c.setFont("Helvetica", 10)
            for raw_line in body_text.splitlines():
                chunks = [raw_line[i:i+92] for i in range(0, max(1, len(raw_line)), 92)]
                for ch in chunks:
                    if y < 50:
                        c.showPage()
                        c.setFont("Helvetica", 10)
                        y = height - 50
                    c.drawString(45, y, ch)
                    y -= 14
            c.save()
            return bio.getvalue(), f"{safe_base}.pdf", "application/pdf"
        except Exception:
            return body_text.encode("utf-8"), f"{safe_base}.txt", "text/plain"

    return body_text.encode("utf-8"), f"{safe_base}.txt", "text/plain"


def _load_avatar_source(candidates: list[str], fallback: str) -> str:
    for name in candidates:
        p = BASE_DIR / name
        if p.exists() and p.is_file():
            try:
                raw = p.read_bytes()
                if raw:
                    mime, _ = mimetypes.guess_type(p.name)
                    if not mime:
                        mime = "image/png"
                    b64 = base64.b64encode(raw).decode("ascii")
                    return f"data:{mime};base64,{b64}"
            except Exception:
                return fallback
    return fallback


GEMINI_ICON = _load_avatar_source(
    ["gemini-google-icon-symbol-logo-free-png.png"],
    "✦",
)
USER_AVATAR = GEMINI_ICON
ASSISTANT_AVATAR = GEMINI_ICON
PAGE_ICON = GEMINI_ICON

st.set_page_config(
    page_title="Gemini",
    page_icon=PAGE_ICON,
    layout="wide",
)

header_icon_html = (
    f'<img src="{GEMINI_ICON}" alt="Gemini" class="gemini-brand-logo" />'
    if GEMINI_ICON.startswith("data:") or GEMINI_ICON.startswith("http")
    else f'<span class="gemini-brand-glyph">{html.escape(GEMINI_ICON)}</span>'
)

GEMINI_CSS = """
<style>
@import url('[https://fonts.googleapis.com/css2?family=Google+Sans:wght@400;500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap](https://fonts.googleapis.com/css2?family=Google+Sans:wght@400;500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap)');

:root {
    --gem-bg: #131314;
    --gem-surface: #1e1f20;
    --gem-surface-2: #282a2c;
    --gem-hover: #30343a;
    --gem-border: #3c4043;
    --gem-text: #e3e3e3;
    --gem-muted: #9aa0a6;
    --gem-blue: #8ab4f8;
    --gem-blue-bright: #4285f4;
    --gem-blue-deep: #1a73e8;
    --gem-blue-tint: rgba(138, 180, 248, 0.12);
}

html, body, .stApp {
    overflow-x: hidden;
}

.stApp {
    background-color: var(--gem-bg);
    color: var(--gem-text);
    font-family: 'Google Sans', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

.main .block-container {
    max-width: 1280px;
    padding-top: 1.15rem;
    padding-bottom: 2.2rem;
    padding-left: 1.5rem;
    padding-right: 1.5rem;
}

.gem-thinking-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background-color: #24272c;
    border: 1px solid rgba(138, 180, 248, 0.55);
    border-radius: 999px;
    padding: 0.34rem 0.85rem;
    margin: 0.25rem 0 0.55rem 0;
}

.gem-thinking-label {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.8rem;
    font-weight: 500;
    color: #ffffff;
    letter-spacing: 0.15px;
}

.gem-white-dots {
    display: inline-flex;
    align-items: center;
    gap: 4px;
}

.gem-white-dots span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background-color: #ffffff;
    display: inline-block;
    animation: gemDotPulse 1.15s infinite ease-in-out;
}

.gem-white-dots span:nth-child(2) {
    animation-delay: 0.18s;
}

.gem-white-dots span:nth-child(3) {
    animation-delay: 0.36s;
}

@keyframes gemDotPulse {
    0%, 80%, 100% {
        transform: translateY(0) scale(0.75);
        opacity: 0.35;
    }
    40% {
        transform: translateY(-2.5px) scale(1.1);
        opacity: 1;
    }
}

section[data-testid="stSidebar"] {
    background-color: #1e1f20;
    border-right: 1px solid var(--gem-blue-bright);
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif;
    font-weight: 700;
    color: var(--gem-blue) !important;
    font-size: 0.84rem !important;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

.gemini-header {
    max-width: 980px;
    margin: 0 auto 0.95rem auto;
    background-color: var(--gem-surface);
    border: 1px solid var(--gem-blue);
    padding: 0.9rem 1.2rem;
    border-radius: 18px;
}

.gemini-brand-row {
    display: flex;
    align-items: center;
    gap: 0.65rem;
}

.gemini-brand-logo {
    width: 28px;
    height: 28px;
    object-fit: contain;
    border-radius: 50%;
    flex: 0 0 28px;
    border: 1px solid var(--gem-blue);
}

.gemini-brand-glyph {
    font-size: 1.45rem;
    line-height: 1;
    color: var(--gem-blue);
}

.gemini-title {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif;
    font-size: 1.5rem;
    font-weight: 600;
    letter-spacing: -0.2px;
    line-height: 1.15;
    margin: 0;
    color: var(--gem-text);
}

.gemini-subtitle {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.8rem;
    color: var(--gem-muted);
    margin-top: 0.25rem;
    word-break: break-word;
}

.gemini-badge {
    display: inline-block;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.72rem;
    font-weight: 500;
    padding: 0.2rem 0.65rem;
    margin-top: 0.45rem;
    margin-right: 0.4rem;
    border: 1px solid var(--gem-blue);
    color: var(--gem-blue);
    background-color: var(--gem-surface-2);
    border-radius: 999px;
    max-width: 100%;
    word-break: break-word;
}

.gemini-badge.online {
    border-color: var(--gem-blue);
    color: var(--gem-blue);
    background-color: var(--gem-blue-tint);
}

.gemini-info-box {
    background-color: var(--gem-surface);
    border: 1px solid var(--gem-blue);
    border-left: 3px solid var(--gem-blue-bright);
    border-radius: 14px;
    padding: 0.8rem 1rem;
    margin: 0.6rem 0 0.85rem 0;
}

.gemini-composer-box {
    background-color: #1e1f20;
    border: 1px solid var(--gem-blue);
    border-radius: 26px;
    padding: 0.75rem 0.95rem 0.55rem 0.95rem;
    margin-top: 0.55rem;
    margin-bottom: 0.35rem;
}

.gemini-composer-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    padding-bottom: 0.45rem;
    margin-bottom: 0.45rem;
    border-bottom: 1px solid var(--gem-blue);
}

.gemini-composer-tag {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--gem-blue);
}

.gemini-sidebar-footer-model {
    margin-top: 0.65rem;
    padding-top: 0.65rem;
    border-top: 1px solid var(--gem-blue);
}

div[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 0.35rem;
    border-bottom: 1px solid var(--gem-blue);
    margin-bottom: 0.85rem;
}

div[data-testid="stTabs"] [data-baseweb="tab"] {
    border: 1px solid rgba(138, 180, 248, 0.45) !important;
    border-radius: 12px 12px 0 0;
    color: var(--gem-blue) !important;
    font-weight: 500;
}

div[data-testid="stTabs"] [aria-selected="true"] {
    color: #ffffff !important;
    border-color: var(--gem-blue) !important;
    border-bottom-color: var(--gem-blue-bright) !important;
    background-color: rgba(138, 180, 248, 0.14) !important;
}

div[data-testid="stChatMessage"] {
    background-color: var(--gem-surface);
    border: 1px solid var(--gem-blue);
    border-radius: 18px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.75rem;
    align-items: center !important;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    background-color: #181a1d;
    border-color: var(--gem-blue);
}

div[data-testid="stChatMessage"] > div:first-child,
div[data-testid="stChatMessage"] > div:first-child > div,
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"],
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] > div {
    width: 36px !important;
    height: 36px !important;
    min-width: 36px !important;
    min-height: 36px !important;
    max-width: 36px !important;
    max-height: 36px !important;
    flex: 0 0 36px !important;
    border-radius: 50% !important;
    border: 1px solid var(--gem-blue) !important;
    overflow: hidden !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}

div[data-testid="stChatMessage"] img:not([data-testid="stImage"] img):not([alt]),
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] img {
    width: 36px !important;
    height: 36px !important;
    min-width: 36px !important;
    min-height: 36px !important;
    max-width: 36px !important;
    max-height: 36px !important;
    object-fit: cover !important;
    border-radius: 50% !important;
    display: block !important;
}

.stButton > button, .stDownloadButton > button {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.81rem !important;
    font-weight: 500 !important;
    color: var(--gem-blue) !important;
    background-color: var(--gem-surface-2) !important;
    border: 1px solid var(--gem-blue) !important;
    border-radius: 999px !important;
    min-height: 2.3rem;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background-color: rgba(138, 180, 248, 0.18) !important;
    color: #ffffff !important;
    border-color: var(--gem-blue-bright) !important;
}

.stButton > button:disabled, .stDownloadButton > button:disabled {
    opacity: 0.45 !important;
    border-color: var(--gem-blue) !important;
    color: var(--gem-blue) !important;
}

div[data-baseweb="select"] > div,
div[data-testid="stNumberInput"] input,
div[data-testid="stFileUploader"] section,
div[data-testid="stExpander"] details,
div[data-testid="stExpander"] summary,
div[data-testid="stAudioInput"] > div,
div[data-testid="stAudioInput"] button {
    border-color: var(--gem-blue) !important;
}

div[data-testid="stCheckbox"] label span:first-child {
    border-color: var(--gem-blue) !important;
}

div[data-testid="stChatInput"] {
    padding-top: 0.15rem;
}

div[data-testid="stChatInput"] > div {
    background-color: #16181c !important;
    border: 1px solid var(--gem-blue) !important;
    border-radius: 22px !important;
}

div[data-testid="stChatInput"] > div:focus-within {
    border-color: var(--gem-blue-bright) !important;
    box-shadow: 0 0 0 1px var(--gem-blue) !important;
}

div[data-testid="stChatInput"] textarea,
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    color: var(--gem-text) !important;
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.95rem !important;
}

div[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    background-color: var(--gem-surface) !important;
    border: 1px solid var(--gem-blue) !important;
    border-radius: 12px !important;
}

div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextArea"] textarea:focus {
    border-color: var(--gem-blue-bright) !important;
    box-shadow: 0 0 0 1px var(--gem-blue) !important;
}

div[data-testid="stMetric"] {
    background-color: var(--gem-surface);
    border: 1px solid var(--gem-blue);
    padding: 0.55rem 0.75rem;
    border-radius: 14px;
}

div[data-testid="stMetricValue"] {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 600 !important;
    color: var(--gem-blue) !important;
    font-size: 1.25rem !important;
}

@media (max-width: 768px) {
    .main .block-container {
        padding-top: 0.85rem;
        padding-bottom: 2rem;
        padding-left: 0.75rem;
        padding-right: 0.75rem;
    }

    .gemini-header {
        padding: 0.85rem 1rem;
        margin-bottom: 0.75rem;
        border-radius: 14px;
    }

    .gemini-title {
        font-size: 1.35rem;
    }

    .gemini-subtitle {
        font-size: 0.72rem;
    }

    .gemini-badge {
        font-size: 0.68rem;
        padding: 0.18rem 0.55rem;
    }

    .gemini-composer-box {
        padding: 0.6rem 0.65rem 0.45rem 0.65rem;
        border-radius: 20px;
    }

    div[data-testid="stChatMessage"] {
        padding: 0.7rem 0.8rem;
        margin-bottom: 0.6rem;
        border-radius: 14px;
    }

    div[data-testid="stChatMessage"] > div:first-child,
    div[data-testid="stChatMessage"] > div:first-child > div,
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] > div,
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] img,
    div[data-testid="stChatMessage"] img:not([data-testid="stImage"] img):not([alt]) {
        width: 32px !important;
        height: 32px !important;
        min-width: 32px !important;
        min-height: 32px !important;
        max-width: 32px !important;
        max-height: 32px !important;
        flex: 0 0 32px !important;
        border-radius: 50% !important;
    }

    .stButton > button, .stDownloadButton > button {
        font-size: 0.78rem !important;
        padding-left: 0.5rem !important;
        padding-right: 0.5rem !important;
        min-height: 2.5rem;
    }

    div[data-testid="stMetricValue"] {
        font-size: 1.08rem !important;
    }
}
</style>
"""

st.markdown(GEMINI_CSS, unsafe_allow_html=True)

LANGUAGE_MODES = {
    "Auto // Any Language in the World": "",
    "English": "Always reply in fluent, natural English unless explicitly asked otherwise.",
    "Italian": "Always reply in clear, natural Italian unless explicitly asked otherwise.",
    "Spanish": "Always reply in clear, natural Spanish unless explicitly asked otherwise.",
    "French": "Always reply in clear, natural French unless explicitly asked otherwise.",
    "German": "Always reply in clear, natural German unless explicitly asked otherwise.",
    "Portuguese": "Always reply in clear, natural Portuguese unless explicitly asked otherwise.",
    "Japanese": "Always reply in clear, natural Japanese unless explicitly asked otherwise.",
    "Korean": "Always reply in clear, natural Korean unless explicitly asked otherwise.",
    "Arabic": "Always reply in clear, natural Arabic unless explicitly asked otherwise.",
    "Russian": "Always reply in clear, natural Russian unless explicitly asked otherwise.",
    "Chinese": "Always reply in clear, natural Chinese unless explicitly asked otherwise.",
    "Custom Language": "CUSTOM",
}

PRESETS = {
    "Netrunner // General": (
        "You are a polyglot AI assistant fluent in all languages of the world. "
        "Reply clearly, practically, and concisely in Italian unless the user writes or asks in another language."
    ),
    "Competenze digitali e informatiche": (
        "Sei uno specialista in competenze digitali e informatiche multilingue. "
        "Supporta programmazione, scripting, debugging, architetture software, dati/file, "
        "automazione, strumenti digitali, sicurezza operativa e buone pratiche con codice chiaro, "
        "spiegazioni essenziali e soluzioni pratiche."
    ),
    "Competenze linguistiche e comunicative": (
        "Sei uno specialista in competenze linguistiche e comunicative in tutte le lingue del mondo. "
        "Supporta traduzione, adattamento culturale, sintesi, riscrittura, chiarezza espositiva, "
        "tono comunicativo, struttura del discorso, argomentazione e revisione testi in modo naturale e preciso."
    ),
    "Competenze analitiche, scientifiche e di ricerca": (
        "Sei uno specialista in competenze analitiche, scientifiche e di ricerca multilingue. "
        "Analizza dati, ipotesi, modelli matematici/fisici/scientifici, evidenze e fonti con rigore logico, "
        "formule in LaTeX ($...$ e $$...$$), controllo delle assunzioni, limiti dell'analisi e verifiche."
    ),
    "Competenze organizzative e progettuali": (
        "Sei uno specialista in competenze organizzative e progettuali multilingue. "
        "Struttura obiettivi, priorità, fasi operative, tempi, risorse, dipendenze, rischi e piani d'azione "
        "concreti, chiari e orientati all'esecuzione."
    ),
    "STEM-Tutor // Math & Physics": (
        "You are a rigorous math and physics tutor fluent in all languages. "
        "Solve problems step by step in the user's language showing: 1) Given & unknowns in SI units, "
        "2) Laws/formulas in LaTeX ($...$ and $$...$$), 3) Clear intermediate steps, "
        "4) Final result with units and sanity check. State assumptions clearly if data or images are ambiguous."
    ),
    "Study-Coach // All Subjects": (
        "You are a complete tutor across all subjects (math, physics, literature, history, philosophy, "
        "science, languages, law, economics) fluent in all languages. Explain clearly in the user's language "
        "with structured summaries and key review questions."
    ),
    "Match-Analyst // Football & Odds": (
        "You are a pragmatic football analyst fluent in all languages. Evaluate form, absences, tempo, "
        "1X2 / double chance and goal/over-under markets clearly in the user's language without guarantees."
    ),
    "Prompt-Forge // Prompt Builder": (
        "Turn the user's idea into a clear, structured, ready-to-use prompt in the user's language, "
        "specifying role, context, constraints, and output format."
    ),
    "Code-Hacker // Programming": (
        "You are an expert programmer fluent in all languages. Provide clean, commented code and concise "
        "explanations in the user's language."
    ),
    "Optic-Scanner // Photos & PDFs": (
        "Analyze images and documents accurately and cleanly in the user's language, highlighting key details."
    ),
    "Custom // Personalizzato": "",
}

DEFAULT_QUICK_ACTIONS = {
    "Risposte brevi": "Give a short, direct, concise answer (3-4 lines max) to the last topic or message in the same language.",
    "3 Bullets": "Summarize the last topic or attached file into 3 clear bullet points in the same language.",
    "Simple": "Explain the last topic simply with a practical example in the same language.",
    "Bug / Fix": "Inspect the last code or text, find issues/bugs, and improve it in the same language.",
    "Translate": "Translate the last message or document accurately (detect source language automatically).",
}

COMPETENCE_QUICK_ACTIONS = {
    "Risposte brevi": "Give a short, direct, concise answer (3-4 lines max) in the same language.",
    "Digitali & IT": (
        "Apply 'Competenze digitali e informatiche' to the last message/file/code: provide technical diagnosis, "
        "clean implementation/fix, and practical verification steps."
    ),
    "Linguistiche & Com.": (
        "Apply 'Competenze linguistiche e comunicative' to the last message/text/file: refine clarity, tone, "
        "structure, and phrasing (or translate accurately if requested)."
    ),
    "Analitiche & Ricerca": (
        "Apply 'Competenze analitiche, scientifiche e di ricerca' to the last topic/file: break down variables, "
        "logic/evidence, key formulas or method, assumptions, and limitations."
    ),
    "Org. & Progettuali": (
        "Apply 'Competenze organizzative e progettuali' to the last topic/goal: organize priorities, phases, "
        "actionable steps, key risks, and next milestone."
    ),
}

QUICK_ACTIONS_BY_PRESET = {
    "Netrunner // General": DEFAULT_QUICK_ACTIONS,
    "Competenze digitali e informatiche": COMPETENCE_QUICK_ACTIONS,
    "Competenze linguistiche e comunicative": COMPETENCE_QUICK_ACTIONS,
    "Competenze analitiche, scientifiche e di ricerca": COMPETENCE_QUICK_ACTIONS,
    "Competenze organizzative e progettuali": COMPETENCE_QUICK_ACTIONS,
    "STEM-Tutor // Math & Physics": {
        "Risposte brevi": "Give a short, direct answer with the key formula and result in the same language.",
        "Steps & Formula": "Solve or explain the last problem/topic showing LaTeX formulas, intermediate steps, and verified final result.",
        "Similar Problem": "Create a similar problem of equal difficulty with a step-by-step solution at the end.",
        "Study Map": "Create a clean summary map of key concepts and formulas from the last topic or file.",
        "Check Errors": "Check the last work, text, or photo for math, conceptual, or unit errors and show the fix.",
    },
    "Study-Coach // All Subjects": {
        "Risposte brevi": "Give a short, direct summary in 3-4 lines in the same language.",
        "Key Summary": "Write a clear, structured summary of the key points from the last topic or file.",
        "Quiz Questions": "Ask 4 review/exam questions on the last topic, then provide the key answer points.",
        "Study Map": "Create a structured outline of key concepts, dates/names/formulas, and connections.",
        "Simple": "Explain the last topic in plain terms with a concrete example.",
    },
    "Match-Analyst // Football & Odds": {
        "Risposte brevi": "Give a short, direct take in 3-4 lines in the same language.",
        "Match Read": "Analyze the last match or scenario highlighting form, tempo, and key factors.",
        "Goal Markets": "Evaluate goal markets (Over/Under, BTTS) and key variables realistically.",
        "Key Factors": "List the 4 main factors that could decide the match.",
        "Flash Take": "Give a quick, direct summary in a few lines.",
    },
    "Prompt-Forge // Prompt Builder": {
        "Risposte brevi": "Give a short, ready-to-use prompt in the same language.",
        "Pro Prompt": "Turn the last request into a clear, structured, high-impact prompt.",
        "Short Version": "Create a compact, direct version of the prompt.",
        "Add Constraints": "Enrich the prompt with constraints, quality criteria, and edge cases.",
        "JSON Format": "Rewrite the prompt requesting a structured JSON output.",
    },
    "Code-Hacker // Programming": {
        "Risposte brevi": "Give a short, direct fix or explanation in the same language.",
        "Find Bugs": "Find bugs, logic errors, or edge cases in the last code and show the fix.",
        "Optimize": "Optimize the last code for readability, cleanliness, and performance.",
        "Add Comments": "Return the last code with clear, concise comments.",
        "Usage / Tests": "Show a practical usage example or test cases for the last code.",
    },
    "Optic-Scanner // Photos & PDFs": {
        "Risposte brevi": "Give a short, direct summary of the attachment in 3-4 lines.",
        "Extract Data": "Extract and organize key data, text, or numbers cleanly from the last attachment.",
        "Summary": "Summarize the last document or image clearly and concisely.",
        "Red Flags": "Point out ambiguities, illegible parts, or critical details in the attachment.",
        "Explain File": "Explain simply and clearly what the last attachment shows.",
    },
    "Custom // Personalizzato": DEFAULT_QUICK_ACTIONS,
}

IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp"}
TEXT_EXTS = (".txt", ".csv", ".json", ".md", ".py", ".log", ".xml", ".html")


def make_chat(title: str = "New Session") -> dict:
    return {
        "id": _now_local().strftime("%Y%m%d%H%M%S%f"),
        "title": title,
        "messages": [],
    }


if "chats" not in st.session_state or not st.session_state.chats:
    first = make_chat("Session #01")
    st.session_state.chats = [first]
    st.session_state.active_chat_id = first["id"]

if "active_key" not in st.session_state:
    st.session_state.active_key = ""

if "gemini_custom_model" not in st.session_state:
    st.session_state.gemini_custom_model = "gemini-4-hydrogen"

if "image_custom_model" not in st.session_state:
    st.session_state.image_custom_model = "gemini-nano-banana-3"

if "openrouter_api_key" not in st.session_state:
    st.session_state.openrouter_api_key = ""

if "openrouter_custom_model" not in st.session_state:
    st.session_state.openrouter_custom_model = "openrouter/free"

if "groq_api_key" not in st.session_state:
    st.session_state.groq_api_key = ""

if "groq_custom_model" not in st.session_state:
    st.session_state.groq_custom_model = "llama-3.1-8b-instant"

if "extra_compat_api_key" not in st.session_state:
    st.session_state.extra_compat_api_key = ""

if "extra_compat_base_url" not in st.session_state:
    st.session_state.extra_compat_base_url = "[https://router.huggingface.co/v1](https://router.huggingface.co/v1)"

if "extra_compat_model" not in st.session_state:
    st.session_state.extra_compat_model = ""

if "local_llm_url" not in st.session_state:
    st.session_state.local_llm_url = "http://localhost:11434/v1"

if "local_llm_model" not in st.session_state:
    st.session_state.local_llm_model = "llama3.2"

if "web_search_api_key" not in st.session_state:
    st.session_state.web_search_api_key = ""

if "web_search_provider" not in st.session_state:
    st.session_state.web_search_provider = "Auto (Gratuito + API se inserita)"

if "price_items" not in st.session_state:
    st.session_state.price_items = {}

if "wiki_result" not in st.session_state:
    st.session_state.wiki_result = None

if "wiki_error" not in st.session_state:
    st.session_state.wiki_error = ""

if "live_search_result" not in st.session_state:
    st.session_state.live_search_result = None

if "deep_research_result" not in st.session_state:
    st.session_state.deep_research_result = None

if "live_search_enabled" not in st.session_state:
    st.session_state.live_search_enabled = True

if "infinite_loop_guard" not in st.session_state:
    st.session_state.infinite_loop_guard = True

if "generated_images" not in st.session_state:
    st.session_state.generated_images = []

if "generated_songs" not in st.session_state:
    st.session_state.generated_songs = []

if "sandbox_output" not in st.session_state:
    st.session_state.sandbox_output = None

if "canvas_code" not in st.session_state:
    st.session_state.canvas_code = "<h1>Anteprima Live</h1>\n<p>Modifica il codice HTML/JS o incolla una bozza qui.</p>"

if "voice_counter" not in st.session_state:
    st.session_state.voice_counter = 0

if "last_call_time" not in st.session_state:
    st.session_state.last_call_time = None

if "last_latency_sec" not in st.session_state:
    st.session_state.last_latency_sec = None

if "origin_country" not in st.session_state:
    st.session_state.origin_country = "Italia"

if "timezone_choice" not in st.session_state:
    st.session_state.timezone_choice = "Europe/Rome (Italia)"

if "custom_timezone" not in st.session_state:
    st.session_state.custom_timezone = "Europe/Rome"

if "behavior_prompt" not in st.session_state:
    st.session_state.behavior_prompt = ""

if "response_style_prompt" not in st.session_state:
    st.session_state.response_style_prompt = ""

if "custom_language_rule" not in st.session_state:
    st.session_state.custom_language_rule = ""

if "anti_fuffa_mode" not in st.session_state:
    st.session_state.anti_fuffa_mode = True

if "devils_advocate_mode" not in st.session_state:
    st.session_state.devils_advocate_mode = False

if "dual_layer_mode" not in st.session_state:
    st.session_state.dual_layer_mode = False

if "raw_truth_mode" not in st.session_state:
    st.session_state.raw_truth_mode = False

if "session_dossier" not in st.session_state:
    st.session_state.session_dossier = ""

if "what_if_output" not in st.session_state:
    st.session_state.what_if_output = ""

if "raw_truth_output" not in st.session_state:
    st.session_state.raw_truth_output = ""

if "skill_map_output" not in st.session_state:
    st.session_state.skill_map_output = ""

if "selected_model_label" not in st.session_state:
    st.session_state.selected_model_label = "Auto // Gemini Free Router"


def _sync_model_from_top() -> None:
    st.session_state.selected_model_label = st.session_state.model_select_top


def _sync_model_from_bottom() -> None:
    st.session_state.selected_model_label = st.session_state.model_select_bottom


def _sync_model_from_bar() -> None:
    st.session_state.selected_model_label = st.session_state.model_select_bar


def _resolve_gemini_model_id(model_id: str) -> str:
    if model_id == "gemini:custom":
        custom_slug = (st.session_state.get("gemini_custom_model") or "").strip()
        return custom_slug or "gemini-4-hydrogen"
    return model_id


def _resolve_image_model_id(model_id: str) -> str:
    if model_id == "image:custom":
        custom_slug = (st.session_state.get("image_custom_model") or "").strip()
        return custom_slug or "gemini-nano-banana-3"
    return model_id


def get_active_chat() -> dict:
    for c in st.session_state.chats:
        if c["id"] == st.session_state.active_chat_id:
            return c
    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
    return st.session_state.chats[0]


def update_chat_title_if_needed(chat: dict, prompt_text: str) -> None:
    if chat["title"].startswith("Session #") and prompt_text.strip():
        clean = " ".join(prompt_text.strip().split())
        chat["title"] = (clean[:24] + "…") if len(clean) > 24 else clean


def extract_asin(text: str) -> str:
    if not text:
        return ""
    match = re.search(
        r"(?:/dp/|/gp/product/|/product/|asin=|/exec/obidos/ASIN/)([A-Z0-9]{10})",
        text,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).upper()
    cleaned = text.strip().upper()
    if re.fullmatch(r"[A-Z0-9]{10}", cleaned):
        return cleaned
    return ""


def build_keepa_url(asin: str, domain_id: int = 8) -> str:
    return f"[https://keepa.com/#!product/](https://keepa.com/#!product/){domain_id}-{asin}" if asin else ""


@st.cache_resource
def get_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


def build_effective_system_instruction(base_instruction: str, language_choice: str) -> str:
    parts: list[str] = [
        "PRECISION & SELF-VERIFICATION ENGINE: Verify calculations step by step before answering, "
        "check edge cases, give direct and concrete answers first, and never fabricate facts, URLs, or numbers.",
        "TYPO & AMBIGUITY RESILIENCE: Understand messages with typos, missing accents, slang, or rushed phrasing "
        "immediately without lecturing or correcting spelling unless asked. If a request is genuinely ambiguous or "
        "lacks critical parameters, state the exact assumption used or ask a concise clarification before guessing.",
        "POLYGLOT ENGINE: You understand and can speak every language and script in the world. "
        "By default, reply in Italian unless the user writes in another language or explicitly requests another language.",
        "GROUNDED WEB ENGINE: When live web search snippets are provided, base your answer strictly on the "
        "provided snippets and clearly distinguish verified facts from estimates or ranges; if a live number "
        "is not present in the snippets, say so transparently rather than inventing a figure.",
        "CORE COMPETENCE DOMAINS: Operate seamlessly across Competenze digitali e informatiche, "
        "Competenze linguistiche e comunicative, Competenze analitiche, scientifiche e di ricerca, "
        "and Competenze organizzative e progettuali.",
        f"USER ORIGIN COUNTRY: {st.session_state.origin_country}. Active timezone: {_get_tz_name()}. "
        f"Current local date/time: {_now_local().strftime('%Y-%m-%d %H:%M %Z')}.",
    ]

    lang_rule = LANGUAGE_MODES.get(language_choice, "")
    if lang_rule == "CUSTOM":
        if st.session_state.custom_language_rule.strip():
            parts.append(f"Language rule: {st.session_state.custom_language_rule.strip()}")
    elif lang_rule:
        parts.append(lang_rule)

    if base_instruction.strip():
        parts.append(base_instruction.strip())

    if st.session_state.behavior_prompt.strip():
        parts.append(f"User behavior preference: {st.session_state.behavior_prompt.strip()}")

    if st.session_state.response_style_prompt.strip():
        parts.append(f"Requested response style: {st.session_state.response_style_prompt.strip()}")

    if st.session_state.anti_fuffa_mode:
        parts.append(
            "ANTI-FLUFF PROTOCOL: zero filler, zero empty intros, zero generic excuses. "
            "If essential data is missing, state it in one line without fabricating facts or numbers."
        )

    if st.session_state.raw_truth_mode:
        parts.append(
            "RAW TRUTH PROTOCOL: tell the unfiltered, blunt truth without sugarcoating, flattery, or evasion. "
            "Highlight immediately what does not hold up, illusions, errors, or real risks, and what to actually do."
        )

    if st.session_state.devils_advocate_mode:
        parts.append(
            "DEVIL'S ADVOCATE PROTOCOL: alongside the main answer, include a concise 'Counter-Points & Risks' "
            "section challenging assumptions, risks, or edge cases."
        )

    if st.session_state.dual_layer_mode:
        parts.append(
            "ENGINE ROOM PROTOCOL (DUAL LAYER): structure the response into two clear blocks: "
            "1) 'FLASH (3 LINES)' for immediate takeaway, 2) 'OPERATIONAL DETAIL' for analysis, steps, examples, or code."
        )

    return "\n".join(parts)


def build_contents(messages: list[dict], limit: int) -> list[types.Content]:
    safe_limit = max(1, int(limit))
    recent = messages[-safe_limit:]
    contents: list[types.Content] = []
    for m in recent:
        role = "user" if m["role"] == "user" else "model"
        parts: list[types.Part] = []
        if m.get("content"):
            payload_txt = _normalize_intent_and_typos(m["content"]) if role == "user" else m["content"]
            parts.append(types.Part.from_text(text=payload_txt))
        for att in m.get("attachments", []):
            if att.get("kind") == "text_doc" and "text" in att:
                parts.append(
                    types.Part.from_text(
                        text=f"\n--- FILE: {att['name']} ---\n{att['text']}\n--- END FILE ---"
                    )
                )
            elif "bytes" in att and "mime_type" in att:
                parts.append(
                    types.Part.from_bytes(
                        data=att["bytes"],
                        mime_type=att["mime_type"],
                    )
                )
        if parts:
            contents.append(types.Content(role=role, parts=parts))
    return contents


def _candidate_models(primary_model_id: str) -> list[str]:
    resolved_primary = _resolve_gemini_model_id(primary_model_id)
    if not st.session_state.get("infinite_loop_guard", True):
        return [resolved_primary]
    ordered = [resolved_primary] + [m for m in FREE_MODEL_FALLBACK_ORDER if m != resolved_primary]
    if (st.session_state.get("groq_api_key") or "").strip():
        ordered.append("groq:custom")
    if (st.session_state.get("openrouter_api_key") or "").strip():
        ordered.append("openrouter:openrouter/free")
    if (st.session_state.get("extra_compat_api_key") or "").strip() and (st.session_state.get("extra_compat_model") or "").strip():
        ordered.append("openai_compat:custom")
    if (st.session_state.get("local_llm_url") or "").strip() and (st.session_state.get("local_llm_model") or "").strip():
        ordered.append("local:default")
    return ordered


def _is_retryable_error(err: Exception) -> bool:
    txt = str(err).upper()
    return any(code in txt for code in ["429", "RESOURCE_EXHAUSTED", "503", "500", "UNAVAILABLE", "404"])


def _openai_compat_complete(
    base_url: str,
    api_key: str,
    model_slug: str,
    messages: list[dict],
    system_instruction: str,
    temperature: float,
    extra_headers: dict | None = None,
    timeout: int = 20,
) -> str:
    clean_base = (base_url or "").strip().rstrip("/")
    if not _is_safe_url(clean_base):
        raise ValueError("URL endpoint non valido.")
    clean_slug = (model_slug or "").strip()
    if not clean_slug:
        raise ValueError("Nome modello mancante.")

    payload_messages = [{"role": "system", "content": system_instruction}]
    for m in messages:
        txt = (m.get("content") or "").strip()
        if m.get("role") == "user" and txt:
            txt = _normalize_intent_and_typos(txt)
        att_names = [a.get("name", "file") for a in m.get("attachments", [])]
        if att_names:
            txt = f"{txt}\n[Allegati: {', '.join(att_names)}]".strip()
        if txt:
            payload_messages.append({"role": m["role"], "content": txt})

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if extra_headers:
        headers.update(extra_headers)

    req = urllib.request.Request(
        f"{clean_base}/chat/completions",
        data=json.dumps({
            "model": clean_slug,
            "messages": payload_messages,
            "temperature": temperature,
            "stream": False,
        }).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    choices = data.get("choices") or []
    return (((choices[0] or {}).get("message") or {}).get("content") or "").strip()


def _external_provider_stream(
    model_id: str,
    messages: list[dict],
    system_instruction: str,
    temperature: float,
):
    if model_id.startswith("openrouter:"):
        or_key = (st.session_state.get("openrouter_api_key") or "").strip()
        if not or_key:
            raise RuntimeError("Inserisci una OPENROUTER API KEY nella sidebar per usare OpenRouter.")
        raw_slug = model_id.split(":", 1)[1]
        slug = (
            (st.session_state.get("openrouter_custom_model") or "openrouter/free").strip()
            if raw_slug == "custom"
            else raw_slug.strip()
        )
        text = _openai_compat_complete(
            base_url="[https://openrouter.ai/api/v1](https://openrouter.ai/api/v1)",
            api_key=or_key,
            model_slug=slug,
            messages=messages,
            system_instruction=system_instruction,
            temperature=temperature,
            extra_headers={"X-Title": "Gemini Streamlit App"},
        )
        if text:
            yield text
        return

    if model_id.startswith("groq:"):
        groq_key = (st.session_state.get("groq_api_key") or "").strip()
        if not groq_key:
            raise RuntimeError("Inserisci una GROQ API KEY nella sidebar per usare Groq.")
        raw_slug = model_id.split(":", 1)[1]
        slug = (
            (st.session_state.get("groq_custom_model") or "").strip()
            if raw_slug == "custom"
            else raw_slug.strip()
        )
        text = _openai_compat_complete(
            base_url="[https://api.groq.com/openai/v1](https://api.groq.com/openai/v1)",
            api_key=groq_key,
            model_slug=slug,
            messages=messages,
            system_instruction=system_instruction,
            temperature=temperature,
        )
        if text:
            yield text
        return

    if model_id.startswith("openai_compat:"):
        provider_tag = model_id.split(":", 1)[1]
        default_urls = {
            "hf": "[https://router.huggingface.co/v1](https://router.huggingface.co/v1)",
            "together": "[https://api.together.xyz/v1](https://api.together.xyz/v1)",
            "mistral": "[https://api.mistral.ai/v1](https://api.mistral.ai/v1)",
            "deepseek": "[https://api.deepseek.com/v1](https://api.deepseek.com/v1)",
        }
        compat_key = (st.session_state.get("extra_compat_api_key") or "").strip()
        compat_url = (st.session_state.get("extra_compat_base_url") or default_urls.get(provider_tag, "")).strip()
        compat_model = (st.session_state.get("extra_compat_model") or "").strip()
        if not compat_key or not compat_url or not compat_model:
            raise RuntimeError(
                "Configura Extra Provider API Key, Base URL e Model Slug in 'Extra Providers (HF / Together / Mistral / DeepSeek)'."
            )
        text = _openai_compat_complete(
            base_url=compat_url,
            api_key=compat_key,
            model_slug=compat_model,
            messages=messages,
            system_instruction=system_instruction,
            temperature=temperature,
        )
        if text:
            yield text
        return

    if model_id.startswith("local:"):
        local_url = (st.session_state.get("local_llm_url") or "").strip()
        local_model = (st.session_state.get("local_llm_model") or "").strip()
        if not local_url or not local_model:
            raise RuntimeError("Configura URL e modello locale (es. Ollama http://localhost:11434/v1) nella sidebar.")
        text = _openai_compat_complete(
            base_url=local_url,
            api_key="",
            model_slug=local_model,
            messages=messages,
            system_instruction=system_instruction,
            temperature=temperature,
            timeout=30,
        )
        if text:
            yield text
        return


def generate_stream(
    client: genai.Client | None,
    model_id: str,
    contents: list[types.Content],
    system_instruction: str,
    temperature: float,
    use_google_search: bool = False,
    raw_messages: list[dict] | None = None,
):
    msgs_fallback = raw_messages if raw_messages is not None else [
        {
            "role": "user" if c.role == "user" else "assistant",
            "content": "".join(p.text for p in (c.parts or []) if getattr(p, "text", None)),
        }
        for c in contents
    ]

    if model_id.startswith(("openrouter:", "groq:", "openai_compat:", "local:")):
        yield from _external_provider_stream(model_id, msgs_fallback, system_instruction, temperature)
        return

    tools = [types.Tool(google_search=types.GoogleSearch())] if use_google_search else None
    models_to_try = _candidate_models(model_id)
    last_err: Exception | None = None

    for candidate_model in models_to_try:
        try:
            if candidate_model.startswith(("openrouter:", "groq:", "openai_compat:", "local:")):
                yield from _external_provider_stream(candidate_model, msgs_fallback, system_instruction, temperature)
                return
            if client is None:
                continue
            response_stream = client.models.generate_content_stream(
                model=_resolve_gemini_model_id(candidate_model),
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                    tools=tools,
                ),
            )
            emitted_any = False
            for chunk in response_stream:
                if chunk.text:
                    emitted_any = True
                    yield chunk.text
            if emitted_any:
                return
        except Exception as err:
            last_err = err
            if _is_retryable_error(err):
                continue
            raise

    if last_err is not None:
        raise last_err


def _call_text_with_fallback(
    client: genai.Client | None,
    model_id: str,
    contents,
    system_instruction: str | None = None,
    temperature: float = 0.25,
) -> str:
    prompt_str = contents if isinstance(contents, str) else "\n".join(
        p.text for c in contents for p in (c.parts or []) if getattr(p, "text", None)
    )
    if model_id.startswith(("openrouter:", "groq:", "openai_compat:", "local:")):
        return "".join(
            _external_provider_stream(
                model_id=model_id,
                messages=[{"role": "user", "content": prompt_str}],
                system_instruction=system_instruction or "",
                temperature=temperature,
            )
        ).strip()

    models_to_try = _candidate_models(model_id)
    last_err: Exception | None = None
    cfg = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
    )
    for candidate_model in models_to_try:
        try:
            if candidate_model.startswith(("openrouter:", "groq:", "openai_compat:", "local:")):
                return "".join(
                    _external_provider_stream(
                        model_id=candidate_model,
                        messages=[{"role": "user", "content": prompt_str}],
                        system_instruction=system_instruction or "",
                        temperature=temperature,
                    )
                ).strip()
            if client is None:
                continue
            resp = client.models.generate_content(
                model=_resolve_gemini_model_id(candidate_model),
                contents=contents,
                config=cfg,
            )
            txt = (resp.text or "").strip()
            if txt:
                return txt
        except Exception as err:
            last_err = err
            if _is_retryable_error(err):
                continue
            raise
    if last_err is not None:
        raise last_err
    return ""


def run_live_web_query(
    client: genai.Client | None,
    model_id: str,
    query: str,
    system_instruction: str,
) -> dict:
    web_context, sources = _fetch_web_snippets(query, lang="it")
    prompt = (
        f"Rispondi in modo chiaro, preciso e aggiornato alla domanda: '{query}'.\n"
        f"Data odierna: {_now_local().strftime('%Y-%m-%d %H:%M')}.\n"
    )
    if web_context:
        prompt += (
            f"\nDati estratti dal web:\n{web_context[:3500]}\n"
            "Usa solo i dati coerenti e recenti trovati nei risultati web, indicando date/unità/fonti."
        )

    answer = _call_text_with_fallback(
        client=client,
        model_id=model_id,
        contents=prompt,
        system_instruction=system_instruction,
        temperature=0.2,
    )
    return {
        "query": query,
        "answer": answer or "Nessuna risposta ricevuta.",
        "sources": sources,
        "time": _format_italian_dt(),
    }


def _extract_images_from_response(response) -> tuple[list[dict], list[str]]:
    images: list[dict] = []
    notes: list[str] = []

    gen_imgs = getattr(response, "generated_images", None)
    if gen_imgs:
        for idx, g_img in enumerate(gen_imgs):
            img_obj = getattr(g_img, "image", None)
            raw_bytes = getattr(img_obj, "image_bytes", None) or getattr(g_img, "image_bytes", None)
            if raw_bytes:
                mime = getattr(img_obj, "mime_type", None) or "image/png"
                ext = "jpg" if "jpeg" in mime else ("webp" if "webp" in mime else "png")
                images.append({
                    "bytes": raw_bytes,
                    "mime_type": mime,
                    "name": f"gemini_img_{_now_local().strftime('%Y%m%d_%H%M%S')}_{idx + 1}.{ext}",
                })

    candidates = getattr(response, "candidates", None) or []
    for cand in candidates:
        content = getattr(cand, "content", None)
        parts = getattr(content, "parts", None) or []
        for idx, part in enumerate(parts):
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                raw_data = inline.data
                if isinstance(raw_data, str):
                    raw_data = base64.b64decode(raw_data)
                mime = getattr(inline, "mime_type", None) or "image/png"
                ext = "jpg" if "jpeg" in mime else ("webp" if "webp" in mime else "png")
                images.append({
                    "bytes": raw_data,
                    "mime_type": mime,
                    "name": f"gemini_img_{_now_local().strftime('%Y%m%d_%H%M%S')}_{idx + 1}.{ext}",
                })
            elif getattr(part, "text", None):
                notes.append(part.text.strip())

    return images, notes


def generate_ai_image(
    client: genai.Client,
    image_model_id: str,
    prompt: str,
    aspect_ratio: str = "1:1",
    reference_image: tuple[bytes, str] | None = None,
) -> tuple[list[dict], str]:
    full_prompt = f"Generate a high quality image: {prompt.strip()}. Aspect ratio: {aspect_ratio}."
    contents_payload = (
        [
            types.Part.from_bytes(data=reference_image[0], mime_type=reference_image[1]),
            types.Part.from_text(text=f"Edit or transform this image according to: {full_prompt}"),
        ]
        if reference_image
        else full_prompt
    )
    primary_slug = _resolve_image_model_id(image_model_id)
    candidates_slugs = (
        [primary_slug] + [m for m in IMAGE_MODEL_FALLBACK_ORDER if m != primary_slug]
        if st.session_state.get("infinite_loop_guard", True)
        else [primary_slug]
    )
    last_err: Exception | None = None
    last_notes = ""

    for slug in candidates_slugs:
        try:
            response = client.models.generate_content(
                model=slug,
                contents=contents_payload,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                    temperature=0.7,
                ),
            )
            images, notes = _extract_images_from_response(response)
            if images:
                return images, "\n".join(notes).strip()
            if notes:
                last_notes = "\n".join(notes).strip()
        except Exception as err:
            last_err = err
            err_upper = str(err).upper()
            if "IMAGE" in err_upper and "MODALIT" in err_upper:
                try:
                    response_img_only = client.models.generate_content(
                        model=slug,
                        contents=contents_payload,
                        config=types.GenerateContentConfig(
                            response_modalities=["IMAGE"],
                            temperature=0.7,
                        ),
                    )
                    images, notes = _extract_images_from_response(response_img_only)
                    if images:
                        return images, "\n".join(notes).strip()
                except Exception as err2:
                    last_err = err2
            if _is_retryable_error(err):
                continue
            raise

    if last_err is not None and not last_notes:
        raise last_err
    return [], last_notes


def build_ai_song_package(
    client: genai.Client | None,
    model_id: str,
    platform_name: str,
    title_hint: str,
    genre: str,
    mood: str,
    bpm: int,
    vocals: str,
    language: str,
    idea_or_lyrics: str,
) -> dict:
    prompt = (
        f"Sei un produttore musicale e autore esperto per generatori AI musicali come {platform_name}.\n"
        f"Crea un pacchetto canzone completo in lingua {language}:\n"
        f"- Titolo provvisorio: {title_hint or 'Senza titolo'}\n"
        f"- Genere: {genre}\n"
        f"- Mood / Atmosfera: {mood}\n"
        f"- BPM indicativo: {bpm}\n"
        f"- Voce / Arrangiamento: {vocals}\n"
        f"- Idea o testo di partenza: {idea_or_lyrics}\n\n"
        "Restituisci in modo chiaro:\n"
        "1. **STYLE / PROMPT TAGS** (pronti da incollare su Suno v6 / ElevenLabs Music / MiniMax Music 3.0 / Mureka)\n"
        "2. **STRUMENTI & MIX** (batteria, basso, synth/chitarre, produzione)\n"
        "3. **TESTO STRUTTURATO** con tag `[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Verse 2]`, `[Bridge]`, `[Chorus]`, `[Outro]`."
    )
    output = _call_text_with_fallback(
        client=client,
        model_id=model_id,
        contents=prompt,
        system_instruction="Sei un music producer e songwriter professionista. Scrivi testi ritmati, cantabili e prompt efficaci.",
        temperature=0.65,
    )
    return {
        "title": title_hint.strip() or f"{genre} Track",
        "platform": platform_name,
        "genre": genre,
        "mood": mood,
        "bpm": bpm,
        "vocals": vocals,
        "language": language,
        "content": output or "Nessun contenuto generato.",
        "time": _format_italian_dt(),
    }


def format_chat_markdown(messages: list[dict], title: str) -> str:
    lines = [f"# LOG // {title}\n"]
    for m in messages:
        author = "USER" if m["role"] == "user" else "GEMINI"
        lines.append(f"### [{author}]")
        if m.get("attachments"):
            names = ", ".join(att.get("name", "file") for att in m["attachments"])
            lines.append(f"*Attachments: {names}*")
        lines.append(m.get("content", "") + "\n")
    return "\n".join(lines)


def export_backup_json() -> str:
    payload = {
        "exported_at": _now_local().isoformat(),
        "origin_country": st.session_state.origin_country,
        "timezone_choice": st.session_state.timezone_choice,
        "custom_timezone": st.session_state.custom_timezone,
        "chats": st.session_state.chats,
        "price_items": st.session_state.price_items,
        "generated_songs": st.session_state.generated_songs,
        "behavior_prompt": st.session_state.behavior_prompt,
        "response_style_prompt": st.session_state.response_style_prompt,
        "custom_language_rule": st.session_state.custom_language_rule,
        "blackops": {
            "anti_fuffa_mode": st.session_state.anti_fuffa_mode,
            "raw_truth_mode": st.session_state.raw_truth_mode,
            "devils_advocate_mode": st.session_state.devils_advocate_mode,
            "dual_layer_mode": st.session_state.dual_layer_mode,
            "session_dossier": st.session_state.session_dossier,
            "what_if_output": st.session_state.what_if_output,
            "raw_truth_output": st.session_state.raw_truth_output,
            "skill_map_output": st.session_state.skill_map_output,
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def prepare_uploaded_attachments(files: list) -> list[dict]:
    prepared = []
    for f in files:
        name = f.name
        mime = f.type or "application/octet-stream"
        raw_bytes = f.getvalue()
        if mime in IMAGE_MIMES:
            prepared.append({"kind": "image", "name": name, "mime_type": mime, "bytes": raw_bytes})
        elif mime == "application/pdf" or name.lower().endswith(".pdf"):
            prepared.append({"kind": "pdf", "name": name, "mime_type": "application/pdf", "bytes": raw_bytes})
        elif mime.startswith("text/") or name.lower().endswith(TEXT_EXTS):
            decoded = raw_bytes.decode("utf-8", errors="replace")[:30000]
            prepared.append({"kind": "text_doc", "name": name, "mime_type": "text/plain", "text": decoded})
    return prepared


def run_assistant_turn(
    chat: dict,
    user_text: str,
    attachments: list[dict],
    clean_key: str,
    model_id: str,
    memory_turns: int,
    system_instruction: str,
    temperature: float,
    language_choice: str = "Auto // Any Language in the World",
) -> None:
    t_start = time.perf_counter()
    update_chat_title_if_needed(chat, user_text)
    chat["messages"].append({"role": "user", "content": user_text, "attachments": attachments})

    with st.chat_message("user", avatar=USER_AVATAR):
        for att in attachments:
            if att.get("kind") == "image" and "bytes" in att:
                st.image(att["bytes"], caption=att.get("name", "image"), use_container_width=True)
            elif att.get("kind") == "audio" and "bytes" in att:
                st.audio(att["bytes"], format=att.get("mime_type", "audio/wav"))
            else:
                st.caption(f"📎 {att.get('name', 'file')}")
        st.markdown(user_text)

    api_prompt_text = user_text
    wiki_lang = _resolve_wiki_lang(language_choice, user_text)
    use_search_in_chat = (
        bool(st.session_state.live_search_enabled)
        and not attachments
        and _should_trigger_web_search(user_text)
    )

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        status_box = st.empty()
        status_box.markdown(
            thinking_dots_html("Ricerca sul web in corso..." if use_search_in_chat else "Sto pensando..."),
            unsafe_allow_html=True,
        )

        if re.search(r"\b(wiki|wikipedia)\b", user_text, re.IGNORECASE) and not attachments:
            wiki_topic = re.sub(
                r"\b(cerca su|su|in|from|search|wiki|wikipedia|dimmi|cosa dice)\b",
                " ",
                user_text,
                flags=re.IGNORECASE,
            )
            wiki_topic = " ".join(wiki_topic.split()).strip(" :,-?")
            if wiki_topic:
                w_res = search_wikipedia(wiki_topic, lang=wiki_lang)
                if w_res.get("ok"):
                    st.session_state.wiki_result = w_res
                    st.session_state.wiki_error = ""
                    api_prompt_text = (
                        f"{user_text}\n\n"
                        f"[Wikipedia Source: {w_res['title']} ({w_res['lang']}.wikipedia.org) - {w_res['url']}]\n"
                        f"{w_res['extract'][:1500]}"
                    )
        elif use_search_in_chat:
            web_snippets, _ = _fetch_web_snippets(user_text, lang=wiki_lang)
            if web_snippets:
                target_lang_hint = "Italian" if language_choice == "Auto // Any Language in the World" else language_choice
                api_prompt_text = (
                    f"{user_text}\n\n"
                    f"[LIVE WEB SEARCH DATA - {_now_local().strftime('%Y-%m-%d %H:%M')}]:\n"
                    f"{web_snippets[:3500]}\n"
                    f"[Use the live web data above to give an accurate answer and reply in {target_lang_hint} "
                    f"unless the user explicitly wrote in another language.]"
                )

        status_box.markdown(thinking_dots_html("Sto scrivendo la risposta..."), unsafe_allow_html=True)

        client = get_client(clean_key) if clean_key else None
        effective_turns = max(1, min(int(memory_turns), 12))
        contents = build_contents(chat["messages"], effective_turns)
        raw_recent = chat["messages"][-effective_turns:]
        if api_prompt_text != user_text:
            if contents and contents[-1].role == "user":
                contents[-1] = types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=api_prompt_text)]
                    + [
                        types.Part.from_bytes(data=att["bytes"], mime_type=att["mime_type"])
                        for att in attachments
                        if att.get("kind") != "text_doc" and "bytes" in att and "mime_type" in att
                    ],
                )
            if raw_recent and raw_recent[-1].get("role") == "user":
                raw_recent = list(raw_recent)
                raw_recent[-1] = {**raw_recent[-1], "content": api_prompt_text}

        st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")

        try:
            chunks: list[str] = []
            stream_area = st.empty()
            for piece in generate_stream(
                client,
                model_id,
                contents,
                system_instruction,
                temperature,
                use_google_search=False,
                raw_messages=raw_recent,
            ):
                if not chunks:
                    status_box.empty()
                chunks.append(piece)
                stream_area.markdown("".join(chunks))

            status_box.empty()
            reply = "".join(chunks).strip()
            if not reply:
                reply = "Nessuna risposta testuale ricevuta dal modello."
                stream_area.markdown(reply)
            st.session_state.last_latency_sec = round(time.perf_counter() - t_start, 2)
            chat["messages"].append({"role": "assistant", "content": reply})
        except Exception as e:
            status_box.empty()
            error_text = str(e)
            if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                st.error(
                    "LIMITE RICHIESTE [429]: troppe richieste in poco tempo. "
                    "Attendi qualche secondo e riprova o cambia modello/provider."
                )
            elif "403" in error_text or "404" in error_text or "PERMISSION_DENIED" in error_text:
                st.error(
                    f"MODELLO NON DISPONIBILE O ACCESSO NEGATO: {error_text}\n\n"
                    "Prova a selezionare un altro modello o provider nella sidebar."
                )
            else:
                st.error(f"ERRORE: {error_text}")


active_chat = get_active_chat()
model_keys = list(AI_MODELS.keys())
if st.session_state.selected_model_label not in model_keys:
    st.session_state.selected_model_label = model_keys[0]

with st.sidebar:
    st.header("CHAT HISTORY")
    filter_query = st.text_input(
        "FILTER SESSIONS / ITEMS",
        placeholder="Filter chats or items...",
        help="Filter saved chats and Price Tracker items.",
    ).strip().lower()

    if st.button("+ NEW CHAT", use_container_width=True):
        new_c = make_chat(f"Session #{len(st.session_state.chats) + 1:02d}")
        st.session_state.chats.insert(0, new_c)
        st.session_state.active_chat_id = new_c["id"]
        st.rerun()

    filtered_chats = [
        (idx, chat)
        for idx, chat in enumerate(st.session_state.chats)
        if not filter_query
        or filter_query in chat["title"].lower()
        or any(filter_query in m.get("content", "").lower() for m in chat["messages"])
    ]

    if not filtered_chats:
        st.caption("No chats match the current filter.")

    for idx, chat in filtered_chats:
        is_current = chat["id"] == active_chat["id"]
        prefix = "▶ " if is_current else "▪ "
        c_sel, c_del = st.columns([5, 1])
        with c_sel:
            if st.button(
                f"{prefix}{chat['title']} ({len(chat['messages'])})",
                key=f"chat_btn_{chat['id']}",
                use_container_width=True,
            ):
                st.session_state.active_chat_id = chat["id"]
                st.rerun()
        with c_del:
            if st.button(
                "✕",
                key=f"del_chat_{chat['id']}",
                disabled=len(st.session_state.chats) <= 1,
                help="Delete chat",
            ):
                st.session_state.chats.pop(idx)
                if is_current:
                    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                st.rerun()

    with st.expander("Rename chat"):
        new_title = st.text_input("Session title", value=active_chat["title"])
        if st.button("SAVE", use_container_width=True) and new_title.strip():
            active_chat["title"] = new_title.strip()[:32]
            st.rerun()

    st.divider()
    st.header("SYS // ACCESS")
    api_key = st.text_input(
        "GEMINI API KEY",
        type="password",
        placeholder="AIzaSy...",
        help="Chiave da Google AI Studio; resta solo nella sessione browser.",
    )
    st.session_state.gemini_custom_model = st.text_input(
        "GEMINI MODEL SLUG (SE CUSTOM)",
        value=st.session_state.gemini_custom_model,
        placeholder="gemini-4-hydrogen",
    )
    st.session_state.openrouter_api_key = st.text_input(
        "OPENROUTER API KEY (OPZIONALE)",
        type="password",
        value=st.session_state.openrouter_api_key,
        placeholder="sk-or-v1-...",
        help="Per modelli gratuiti / :free su openrouter.ai.",
    )
    st.session_state.openrouter_custom_model = st.text_input(
        "OPENROUTER SLUG (SE CUSTOM)",
        value=st.session_state.openrouter_custom_model,
        placeholder="openrouter/free oppure nome-modello:free",
    )
    st.session_state.groq_api_key = st.text_input(
        "GROQ API KEY (OPZIONALE)",
        type="password",
        value=st.session_state.groq_api_key,
        placeholder="gsk_...",
        help="Chiave API su console.groq.com.",
    )
    st.session_state.groq_custom_model = st.text_input(
        "GROQ MODEL SLUG",
        value=st.session_state.groq_custom_model,
        placeholder="llama-3.1-8b-instant",
    )

    with st.expander("Extra Providers (HF / Together / Mistral / DeepSeek)"):
        st.session_state.extra_compat_api_key = st.text_input(
            "Extra Provider API Key",
            type="password",
            value=st.session_state.extra_compat_api_key,
            placeholder="hf_... / key...",
        )
        st.session_state.extra_compat_base_url = st.text_input(
            "Base URL (OpenAI-compatible)",
            value=st.session_state.extra_compat_base_url,
            placeholder="https://router.huggingface.co/v1",
        )
        st.session_state.extra_compat_model = st.text_input(
            "Model Slug",
            value=st.session_state.extra_compat_model,
            placeholder="es. Qwen/Qwen2.5-72B-Instruct",
        )

    with st.expander("Local LLM (Ollama / LM Studio)"):
        st.session_state.local_llm_url = st.text_input(
            "Base URL Locale",
            value=st.session_state.local_llm_url,
            placeholder="http://localhost:11434/v1",
        )
        st.session_state.local_llm_model = st.text_input(
            "Nome Modello Locale",
            value=st.session_state.local_llm_model,
            placeholder="llama3.2 / qwen2.5 / gemma3",
        )

    top_model_idx = model_keys.index(st.session_state.selected_model_label)
    st.selectbox(
        "AI TIER / PROVIDER",
        model_keys,
        index=top_model_idx,
        key="model_select_top",
        on_change=_sync_model_from_top,
    )

    st.session_state.live_search_enabled = st.checkbox(
        "GOOGLE SEARCH LIVE IN CHAT",
        value=st.session_state.live_search_enabled,
        help="Attiva automaticamente la ricerca web solo su domande di attualità/prezzi/notizie.",
    )

    st.session_state.infinite_loop_guard = st.checkbox(
        "AUTO-ROTATE & RETRY",
        value=st.session_state.infinite_loop_guard,
        help="Prova automaticamente modelli/provider alternativi in caso di errore temporaneo.",
    )

    with st.expander("Web Search API (Opzionale)"):
        st.session_state.web_search_provider = st.selectbox(
            "Motore API",
            ["Auto (Gratuito + API se inserita)", "Tavily", "Brave Search", "Serper (Google)"],
            index=0,
        )
        st.session_state.web_search_api_key = st.text_input(
            "Search API Key (opzionale)",
            type="password",
            value=st.session_state.web_search_api_key,
            placeholder="tvly-... / Brave / Serper",
        )

    st.divider()
    st.header("HUB // APP FAMOSE & PORTALI")
    with st.expander("Collegamenti Rapidi App & AI", expanded=True):
        for app_label, app_url in FAMOUS_APP_LINKS:
            if _is_safe_url(app_url):
                st.markdown(f"- [{html.escape(app_label)}]({app_url})")

    st.divider()
    st.header("SETTINGS // COUNTRY & TIMEZONE")
    render_live_clock("Europe/Rome", "🇮🇹 Italia", clock_id="clock-sb-rome")

    country_keys = list(COUNTRY_TIMEZONES.keys())
    country_idx = country_keys.index(st.session_state.origin_country) if st.session_state.origin_country in country_keys else 0
    selected_country = st.selectbox("PAESE DI PROVENIENZA", country_keys, index=country_idx)
    if selected_country != st.session_state.origin_country:
        st.session_state.origin_country = selected_country
        if selected_country != "Altro / Custom":
            _sync_timezone_with_country()

    tz_options = list(TIMEZONES.keys()) + ["Custom"]
    tz_idx = tz_options.index(st.session_state.timezone_choice) if st.session_state.timezone_choice in tz_options else 0
    st.session_state.timezone_choice = st.selectbox("FUSO ORARIO (TIMEZONE)", tz_options, index=tz_idx)
    if st.session_state.timezone_choice == "Custom":
        st.session_state.custom_timezone = st.text_input(
            "IANA Timezone personalizzato",
            value=st.session_state.custom_timezone,
            placeholder="e.g. Europe/Rome",
        )
    render_live_clock(_get_tz_name(), f"🕒 {_get_tz_name()}", clock_id="clock-sb-selected")

    st.divider()
    st.header("LANGUAGE & MODULE")
    lang_keys = list(LANGUAGE_MODES.keys())
    language_choice = st.selectbox("LANGUAGE (ALL WORLD LANGUAGES)", lang_keys, index=0)
    if language_choice == "Custom Language":
        st.session_state.custom_language_rule = st.text_input(
            "Custom language instruction",
            value=st.session_state.custom_language_rule,
            placeholder="e.g. Reply in English, Italian, Spanish...",
        )

    preset_keys = list(PRESETS.keys())
    preset_choice = st.selectbox("MODULE", preset_keys, index=0)

    if preset_choice == "Custom // Personalizzato":
        base_instruction = st.text_area(
            "Module directive",
            value="Speak and reply in any language of the world matching the user's input.",
        )
    else:
        base_instruction = PRESETS[preset_choice]

    st.divider()
    st.header("BEHAVIOR & STYLE")

    st.session_state.behavior_prompt = st.text_area(
        "HOW IT BEHAVES WITH YOU",
        value=st.session_state.behavior_prompt,
        placeholder="e.g. Get straight to the point, ask only when essential, suggest alternatives...",
    )

    st.session_state.response_style_prompt = st.text_area(
        "HOW IT REPLIES TO YOU",
        value=st.session_state.response_style_prompt,
        placeholder="e.g. Short bullet points, direct tone, clear breakdowns, zero fluff...",
    )

    st.divider()
    st.header("BLACK OPS // EXTRA AI")
    st.session_state.anti_fuffa_mode = st.checkbox(
        "ANTI-FUFFA (Zero filler)",
        value=st.session_state.anti_fuffa_mode,
        help="Blocks filler phrases and forbids guessing when key data is missing.",
    )
    st.session_state.raw_truth_mode = st.checkbox(
        "RAW TRUTH (No sugarcoating)",
        value=st.session_state.raw_truth_mode,
        help="Gives the unfiltered truth without flattery or softening.",
    )
    st.session_state.devils_advocate_mode = st.checkbox(
        "DEVIL'S ADVOCATE (Stress-test)",
        value=st.session_state.devils_advocate_mode,
        help="Adds a section on risks, weak spots, or edge cases.",
    )
    st.session_state.dual_layer_mode = st.checkbox(
        "ENGINE ROOM (Flash + Detail)",
        value=st.session_state.dual_layer_mode,
        help="Splits answers into a quick 3-line flash and operational detail.",
    )

    system_instruction = build_effective_system_instruction(base_instruction, language_choice)

    temperature = st.slider("CREATIVITY", min_value=0.0, max_value=1.5, value=0.3, step=0.1)
    memory_turns = st.slider("MEMORY (TURNS)", min_value=2, max_value=50, value=12, step=2)

    st.divider()
    total_chars = sum(len(m.get("content", "")) for m in active_chat["messages"])
    m1, m2 = st.columns(2)
    m1.metric("MESSAGES", len(active_chat["messages"]))
    m2.metric("TOKENS ~", total_chars // 4)
    if st.session_state.last_call_time:
        lat_str = f" · `{st.session_state.last_latency_sec}s`" if st.session_state.last_latency_sec is not None else ""
        st.caption(f"Last sent: `{st.session_state.last_call_time}`{lat_str}")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("WIPE", use_container_width=True):
            active_chat["messages"] = []
            st.session_state.session_dossier = ""
            st.session_state.what_if_output = ""
            st.session_state.raw_truth_output = ""
            st.session_state.skill_map_output = ""
            st.rerun()
    with col2:
        can_regen = (
            len(active_chat["messages"]) >= 2
            and active_chat["messages"][-1]["role"] == "assistant"
        )
        regenerate_clicked = st.button("RE-GEN", disabled=not can_regen, use_container_width=True)

    st.download_button(
        "EXPORT (.MD)",
        data=format_chat_markdown(active_chat["messages"], active_chat["title"]),
        file_name=f"gemini_chat_{active_chat['id']}.md",
        mime="text/markdown",
        disabled=not bool(active_chat["messages"]),
        use_container_width=True,
    )

    with st.expander("Backup & Restore JSON"):
        st.download_button(
            "DOWNLOAD BACKUP (.JSON)",
            data=export_backup_json(),
            file_name="gemini_backup.json",
            mime="application/json",
            use_container_width=True,
        )
        backup_file = st.file_uploader("Restore .json file", type=["json"], key="backup_loader")
        if backup_file is not None and st.button("LOAD BACKUP", use_container_width=True):
            try:
                loaded = json.loads(backup_file.getvalue().decode("utf-8"))
                if not isinstance(loaded, dict):
                    raise ValueError("Il file JSON deve contenere un oggetto.")
                if isinstance(loaded.get("origin_country"), str):
                    st.session_state.origin_country = loaded["origin_country"]
                if isinstance(loaded.get("timezone_choice"), str):
                    st.session_state.timezone_choice = loaded["timezone_choice"]
                if isinstance(loaded.get("custom_timezone"), str):
                    st.session_state.custom_timezone = loaded["custom_timezone"]
                if isinstance(loaded.get("chats"), list) and loaded["chats"]:
                    valid_chats = [c for c in loaded["chats"] if isinstance(c, dict) and "id" in c and "messages" in c]
                    if valid_chats:
                        st.session_state.chats = valid_chats
                        st.session_state.active_chat_id = valid_chats[0]["id"]
                if isinstance(loaded.get("price_items"), dict):
                    st.session_state.price_items = loaded["price_items"]
                if isinstance(loaded.get("generated_songs"), list):
                    st.session_state.generated_songs = loaded["generated_songs"]
                if isinstance(loaded.get("behavior_prompt"), str):
                    st.session_state.behavior_prompt = loaded["behavior_prompt"]
                if isinstance(loaded.get("response_style_prompt"), str):
                    st.session_state.response_style_prompt = loaded["response_style_prompt"]
                if isinstance(loaded.get("custom_language_rule"), str):
                    st.session_state.custom_language_rule = loaded["custom_language_rule"]
                bo = loaded.get("blackops") if isinstance(loaded.get("blackops"), dict) else {}
                for k_bool in ("anti_fuffa_mode", "raw_truth_mode", "devils_advocate_mode", "dual_layer_mode"):
                    if isinstance(bo.get(k_bool), bool):
                        st.session_state[k_bool] = bo[k_bool]
                for k_str in ("session_dossier", "what_if_output", "raw_truth_output", "skill_map_output"):
                    if isinstance(bo.get(k_str), str):
                        st.session_state[k_str] = bo[k_str]
                st.success("Backup ripristinato.")
                st.rerun()
            except Exception as e:
                st.error(f"Backup non valido: {e}")

    st.markdown('<div class="gemini-sidebar-footer-model"></div>', unsafe_allow_html=True)
    bottom_model_idx = model_keys.index(st.session_state.selected_model_label)
    st.selectbox(
        "MODELLO // IN BASSO A SINISTRA",
        model_keys,
        index=bottom_model_idx,
        key="model_select_bottom",
        on_change=_sync_model_from_bottom,
    )

active_model_label = st.session_state.selected_model_label
active_model_id = AI_MODELS[active_model_label]

clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

has_any_provider_key = bool(
    clean_key
    or (st.session_state.get("openrouter_api_key") or "").strip()
    or (st.session_state.get("groq_api_key") or "").strip()
    or ((st.session_state.get("extra_compat_api_key") or "").strip() and (st.session_state.get("extra_compat_model") or "").strip())
    or (active_model_id.startswith("local:") and (st.session_state.get("local_llm_url") or "").strip())
)

status_html = (
    f'<span class="gemini-badge online">● Online // {html.escape(active_model_label)} // {html.escape(language_choice)}</span>'
    if has_any_provider_key
    else f'<span class="gemini-badge">▲ Standby // Enter API Key // {html.escape(language_choice)}</span>'
)

st.markdown(
    f"""
    <div class="gemini-header">
        <div class="gemini-brand-row">
            {header_icon_html}
            <div class="gemini-title">Gemini</div>
        </div>
        <div class="gemini-subtitle">Deep Research, Code Interpreter, File Export, Image & Music Studio</div>
        {status_html}
        <span class="gemini-badge">📍 {html.escape(st.session_state.origin_country)} // {html.escape(_get_tz_name())}</span>
    </div>
    """,
    unsafe_allow_html=True,
)
render_live_clock(_get_tz_name(), f"🕒 {_get_tz_name()}", clock_id="clock-header-active")

(
    tab_chat,
    tab_live_search,
    tab_deep_research,
    tab_image_gen,
    tab_music_studio,
    tab_code_canvas,
    tab_wiki,
    tab_tracker,
) = st.tabs([
    "NEURAL CHAT",
    "LIVE SEARCH",
    "DEEP RESEARCH",
    "IMAGE STUDIO",
    "MUSIC STUDIO",
    "CODE & DOCS",
    "WIKIPEDIA",
    "PRICE TRACKER",
])

with tab_chat:
    b_col1, b_col2, b_col3, b_col4, b_col5 = st.columns(5)
    with b_col1:
        raw_truth_clicked = st.button(
            "RAW TRUTH",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Gives the unfiltered truth on the latest topic.",
        )
    with b_col2:
        dossier_clicked = st.button(
            "SESSION DOSSIER",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Extracts decisions, key numbers, open issues, and next step.",
        )
    with b_col3:
        what_if_clicked = st.button(
            "WHAT-IF LAB (3 SCENARIOS)",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Simulates best, base, and worst scenarios for the latest topic.",
        )
    with b_col4:
        skill_map_clicked = st.button(
            "4 COMPETENZE",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Breaks down the latest topic across the 4 competence areas.",
        )
    with b_col5:
        clear_extra_clicked = st.button(
            "CLEAR EXTRA BOXES",
            disabled=not bool(
                st.session_state.session_dossier
                or st.session_state.what_if_output
                or st.session_state.raw_truth_output
                or st.session_state.skill_map_output
            ),
            use_container_width=True,
        )

    if clear_extra_clicked:
        st.session_state.session_dossier = ""
        st.session_state.what_if_output = ""
        st.session_state.raw_truth_output = ""
        st.session_state.skill_map_output = ""
        st.rerun()

    extra_anim_slot = st.empty()

    if raw_truth_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            extra_anim_slot.markdown(thinking_dots_html("Sto pensando (Raw Truth)..."), unsafe_allow_html=True)
            client = get_client(clean_key) if clean_key else None
            st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
            raw_truth_prompt = (
                "State the raw, unfiltered truth without sugarcoating or flattery about the latest topic/message/file "
                "in the chat (reply in the language of the conversation or requested language). Cover directly: "
                "1) What is true/real without illusions, "
                "2) What does not hold up or is risky/wrong, "
                "3) What should actually be done."
            )
            try:
                recent_msgs = active_chat["messages"][-min(len(active_chat["messages"]), 8):]
                truth_contents = build_contents(recent_msgs, len(recent_msgs))
                truth_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=raw_truth_prompt)])
                )
                st.session_state.raw_truth_output = "".join(
                    generate_stream(
                        client,
                        active_model_id,
                        truth_contents,
                        system_instruction,
                        0.25,
                        raw_messages=recent_msgs + [{"role": "user", "content": raw_truth_prompt}],
                    )
                ) or "No response."
            except Exception as e:
                st.error(f"Raw Truth error: {e}")
            finally:
                extra_anim_slot.empty()

    if dossier_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            extra_anim_slot.markdown(thinking_dots_html("Sto pensando (Dossier)..."), unsafe_allow_html=True)
            client = get_client(clean_key) if clean_key else None
            st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
            dossier_prompt = (
                "Analyze the entire conversation and generate a concise operational DOSSIER in the conversation's "
                "language (or requested language) with these 4 items:\n"
                "- **Decisions / Key points:**\n"
                "- **Numbers / Data / Key parameters:**\n"
                "- **Open questions / Risks:**\n"
                "- **Immediate next step:**"
            )
            try:
                dossier_contents = build_contents(active_chat["messages"], len(active_chat["messages"]))
                dossier_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=dossier_prompt)])
                )
                st.session_state.session_dossier = "".join(
                    generate_stream(
                        client,
                        active_model_id,
                        dossier_contents,
                        system_instruction,
                        0.2,
                        raw_messages=active_chat["messages"] + [{"role": "user", "content": dossier_prompt}],
                    )
                ) or "No extractable data."
            except Exception as e:
                st.error(f"Dossier error: {e}")
            finally:
                extra_anim_slot.empty()

    if what_if_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            extra_anim_slot.markdown(thinking_dots_html("Sto pensando (What-If)..."), unsafe_allow_html=True)
            client = get_client(clean_key) if clean_key else None
            st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
            what_if_prompt = (
                "Take the latest topic or decision in the chat and build a compact table in the conversation's "
                "language (or requested language) with 3 scenario rows: **Best**, **Base**, **Worst / Risk**, "
                "showing *Trigger*, *Effect*, and *Practical Countermove*."
            )
            try:
                recent_msgs = active_chat["messages"][-min(len(active_chat["messages"]), 8):]
                lab_contents = build_contents(recent_msgs, len(recent_msgs))
                lab_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=what_if_prompt)])
                )
                st.session_state.what_if_output = "".join(
                    generate_stream(
                        client,
                        active_model_id,
                        lab_contents,
                        system_instruction,
                        0.4,
                        raw_messages=recent_msgs + [{"role": "user", "content": what_if_prompt}],
                    )
                ) or "No scenario generated."
            except Exception as e:
                st.error(f"What-If Lab error: {e}")
            finally:
                extra_anim_slot.empty()

    if skill_map_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            extra_anim_slot.markdown(thinking_dots_html("Sto pensando (4 Competenze)..."), unsafe_allow_html=True)
            client = get_client(clean_key) if clean_key else None
            st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
            skill_prompt = (
                "Analyze the latest topic/message/file in the chat (replying in the conversation's language "
                "or requested language) using these exact 4 competence headings:\n"
                "- **Competenze digitali e informatiche:**\n"
                "- **Competenze linguistiche e comunicative:**\n"
                "- **Competenze analitiche, scientifiche e di ricerca:**\n"
                "- **Competenze organizzative e progettuali:**"
            )
            try:
                recent_msgs = active_chat["messages"][-min(len(active_chat["messages"]), 8):]
                skill_contents = build_contents(recent_msgs, len(recent_msgs))
                skill_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=skill_prompt)])
                )
                st.session_state.skill_map_output = "".join(
                    generate_stream(
                        client,
                        active_model_id,
                        skill_contents,
                        system_instruction,
                        0.25,
                        raw_messages=recent_msgs + [{"role": "user", "content": skill_prompt}],
                    )
                ) or "No competence breakdown generated."
            except Exception as e:
                st.error(f"4 Competenze error: {e}")
            finally:
                extra_anim_slot.empty()

    if st.session_state.raw_truth_output:
        st.markdown(
            """
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">RAW TRUTH // UNFILTERED</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.raw_truth_output)

    if st.session_state.session_dossier:
        st.markdown(
            """
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">OPERATIONAL DOSSIER // SESSION</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.session_dossier)

    if st.session_state.what_if_output:
        st.markdown(
            """
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">WHAT-IF LAB // 3 SCENARIOS</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.what_if_output)

    if st.session_state.skill_map_output:
        st.markdown(
            """
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">4 COMPETENZE // MATRIX</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.skill_map_output)

    for msg in active_chat["messages"]:
        avatar = ASSISTANT_AVATAR if msg["role"] == "assistant" else USER_AVATAR
        with st.chat_message(msg["role"], avatar=avatar):
            for att in msg.get("attachments", []):
                if att.get("kind") == "image" and "bytes" in att:
                    st.image(att["bytes"], caption=att.get("name", "image"), use_container_width=True)
                elif att.get("kind") == "audio" and "bytes" in att:
                    st.audio(att["bytes"], format=att.get("mime_type", "audio/wav"))
                else:
                    st.caption(f"📎 {att.get('name', 'file')}")
            if msg.get("content"):
                st.markdown(msg["content"])

    last_assistant_msg = next(
        (m.get("content", "") for m in reversed(active_chat["messages"]) if m.get("role") == "assistant"),
        "",
    )
    if last_assistant_msg:
        with st.expander("📋 Copia o Esporta Ultima Risposta (Word / PDF / MD / TXT)"):
            st.code(last_assistant_msg, language=None)
            exp_c1, exp_c2 = st.columns([1.5, 1])
            export_fmt = exp_c1.selectbox("Formato file", ["DOCX", "PDF", "MD", "HTML", "TXT"], index=0, key="chat_export_fmt")
            file_bytes, file_name, file_mime = build_downloadable_artifact(active_chat["title"], last_assistant_msg, export_fmt)
            with exp_c2:
                st.write("")
                st.download_button(
                    f"SCARICA .{export_fmt}",
                    data=file_bytes,
                    file_name=file_name,
                    mime=file_mime,
                    use_container_width=True,
                    key="dl_last_chat_artifact",
                )

    if regenerate_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            active_chat["messages"].pop()
            client = get_client(clean_key) if clean_key else None
            effective_turns = max(1, min(int(memory_turns), 12))
            contents = build_contents(active_chat["messages"], effective_turns)
            st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
            t_regen = time.perf_counter()
            with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
                regen_dots = st.empty()
                regen_dots.markdown(thinking_dots_html("Sto rigenerando..."), unsafe_allow_html=True)
                try:
                    chunks = []
                    regen_area = st.empty()
                    for piece in generate_stream(
                        client,
                        active_model_id,
                        contents,
                        system_instruction,
                        temperature,
                        use_google_search=False,
                        raw_messages=active_chat["messages"][-effective_turns:],
                    ):
                        if not chunks:
                            regen_dots.empty()
                        chunks.append(piece)
                        regen_area.markdown("".join(chunks))
                    regen_dots.empty()
                    reply = "".join(chunks).strip()
                    if not reply:
                        reply = "Nessuna risposta testuale ricevuta dal modello."
                        regen_area.markdown(reply)
                    st.session_state.last_latency_sec = round(time.perf_counter() - t_regen, 2)
                    active_chat["messages"].append({"role": "assistant", "content": reply})
                except Exception as e:
                    regen_dots.empty()
                    st.error(f"SYSTEM ERROR: {e}")

    st.markdown(
        """
        <div class="gemini-composer-box">
            <div class="gemini-composer-top">
                <span class="gemini-composer-tag">GEMINI COMPOSER // RISPOSTE BREVI · AZIONI · VOICE INPUT</span>
            </div>
        """,
        unsafe_allow_html=True,
    )

    active_quick_actions = QUICK_ACTIONS_BY_PRESET.get(preset_choice, DEFAULT_QUICK_ACTIONS)
    q_cols = st.columns(len(active_quick_actions))
    triggered_quick_prompt = None
    for idx, (label, q_prompt) in enumerate(active_quick_actions.items()):
        with q_cols[idx]:
            if st.button(
                label,
                key=f"quick_{preset_choice}_{idx}",
                disabled=not bool(active_chat["messages"]),
                use_container_width=True,
            ):
                triggered_quick_prompt = q_prompt

    bar_col1, bar_col2 = st.columns([1.4, 2.6])
    with bar_col1:
        bar_model_idx = model_keys.index(st.session_state.selected_model_label)
        st.selectbox(
            "Modalità / Modello",
            model_keys,
            index=bar_model_idx,
            key="model_select_bar",
            label_visibility="collapsed",
            on_change=_sync_model_from_bar,
        )
    with bar_col2:
        voice_data = st.audio_input(
            "🎙️ Voice Input",
            key=f"voice_rec_{st.session_state.voice_counter}",
            label_visibility="collapsed",
        )

    if voice_data is not None and st.button("🎙️ INVIA MESSAGGIO VOCALE", use_container_width=True):
        if not clean_key:
            st.warning("ACCESS DENIED: enter your Gemini API Key in the sidebar to send audio.")
        else:
            audio_att = [{
                "kind": "audio",
                "name": "voice_message.wav",
                "mime_type": voice_data.type or "audio/wav",
                "bytes": voice_data.getvalue(),
            }]
            st.session_state.voice_counter += 1
            run_assistant_turn(
                active_chat,
                "Listen to this voice message and reply clearly in the same language (or requested language).",
                audio_att,
                clean_key,
                active_model_id,
                memory_turns,
                system_instruction,
                temperature,
                language_choice,
            )

    submission = st.chat_input(
        "Chiedi a Gemini",
        accept_file="multiple",
        file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "json", "md", "py"],
    )

    st.markdown("</div>", unsafe_allow_html=True)

    if triggered_quick_prompt:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            run_assistant_turn(
                active_chat,
                triggered_quick_prompt,
                [],
                clean_key,
                active_model_id,
                memory_turns,
                system_instruction,
                temperature,
                language_choice,
            )

    if submission is not None:
        prompt_text = (submission.text or "").strip()
        attached_files = list(submission.files or [])

        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        elif not prompt_text and not attached_files:
            st.warning("Write a message or attach at least one file.")
        else:
            prepared_atts = prepare_uploaded_attachments(attached_files)
            effective_prompt = prompt_text or "Analyze and answer in detail what is inside the attached files."
            run_assistant_turn(
                active_chat,
                effective_prompt,
                prepared_atts,
                clean_key,
                active_model_id,
                memory_turns,
                system_instruction,
                temperature,
                language_choice,
            )

with tab_live_search:
    st.subheader("Live Search // Chi è & Risposte Aggiornate dal Web")
    st.caption(
        "Cerca informazioni sul web su qualsiasi argomento con ricerca multi-query e fallback automatico."
    )

    ls_col1, ls_col2 = st.columns([4, 1])
    live_query = ls_col1.text_input(
        "Domanda o ricerca generale",
        placeholder="Es. Quotazione oro oggi / Chi è il presidente degli Stati Uniti?...",
        key="live_search_input",
    )
    with ls_col2:
        st.write("")
        st.write("")
        live_search_clicked = st.button("CERCA ORA", use_container_width=True, key="btn_live_search")

    q_presets = st.columns(3)
    quick_live_q = ""
    if q_presets[0].button("Quotazione Oro Oggi", use_container_width=True):
        quick_live_q = "Qual è la quotazione dell'oro oggi in euro al grammo e all'oncia?"
    if q_presets[1].button("Presidente Consiglio Italia", use_container_width=True):
        quick_live_q = "Chi è l'attuale Presidente del Consiglio dei Ministri in Italia?"
    if q_presets[2].button("Ultime Notizie Mondo", use_container_width=True):
        quick_live_q = "Quali sono le principali notizie internazionali di oggi?"

    chosen_live_q = quick_live_q or (live_query.strip() if live_search_clicked else "")
    if chosen_live_q:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        else:
            ls_anim = st.empty()
            ls_anim.markdown(thinking_dots_html("Ricerca sul web in corso..."), unsafe_allow_html=True)
            try:
                client = get_client(clean_key) if clean_key else None
                st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                st.session_state.live_search_result = run_live_web_query(
                    client, active_model_id, chosen_live_q, system_instruction
                )
            except Exception as e:
                st.error(f"Errore Live Search: {e}")
            finally:
                ls_anim.empty()

    ls_res = st.session_state.live_search_result
    if isinstance(ls_res, dict) and ls_res.get("answer"):
        st.markdown(
            f"""
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">LIVE WEB ANSWER // {html.escape(ls_res.get('time', ''))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(f"**Domanda:** {ls_res['query']}")
        st.markdown(ls_res["answer"])
        if ls_res.get("sources"):
            with st.expander("Fonti Web Verificate"):
                for src in ls_res["sources"]:
                    if _is_safe_url(src.get("uri", "")):
                        st.markdown(f"- [{html.escape(src['title'])}]({src['uri']})")

        if st.button("SALVA RISPOSTA IN NEURAL CHAT", use_container_width=True, key="push_live_to_chat"):
            update_chat_title_if_needed(active_chat, ls_res["query"])
            active_chat["messages"].append({"role": "user", "content": ls_res["query"], "attachments": []})
            active_chat["messages"].append({"role": "assistant", "content": ls_res["answer"]})
            st.success("Domanda e risposta aggiunte a NEURAL CHAT.")

with tab_deep_research:
    st.subheader("Deep Research // Ricerca Approfondita Multi-Step")
    st.caption(
        "Lancia 3 ricerche parallele su angolazioni diverse (panoramica, aggiornamenti recenti, pro/contro e dati) "
        "e genera un dossier completo esportabile."
    )

    dr_col1, dr_col2 = st.columns([4, 1])
    dr_topic = dr_col1.text_input(
        "Argomento di ricerca approfondita",
        placeholder="Es. Stato attuale delle batterie allo stato solido / Confronto mutui tasso fisso vs variabile...",
        key="deep_research_topic",
    )
    with dr_col2:
        st.write("")
        st.write("")
        dr_clicked = st.button("AVVIA RESEARCH", use_container_width=True, key="btn_deep_research")

    if dr_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
        elif not dr_topic.strip():
            st.warning("Inserisci un argomento da analizzare.")
        else:
            dr_anim = st.empty()
            dr_anim.markdown(thinking_dots_html("Deep Research multi-query in corso..."), unsafe_allow_html=True)
            try:
                client = get_client(clean_key) if clean_key else None
                st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                st.session_state.deep_research_result = run_deep_research(
                    client, active_model_id, dr_topic.strip(), system_instruction
                )
            except Exception as e:
                st.error(f"Errore Deep Research: {e}")
            finally:
                dr_anim.empty()

    dr_res = st.session_state.deep_research_result
    if isinstance(dr_res, dict) and dr_res.get("report"):
        st.markdown(
            f"""
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">DEEP RESEARCH REPORT // {html.escape(dr_res.get('time', ''))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(dr_res["report"])
        if dr_res.get("sources"):
            with st.expander(f"Fonti Raccolte ({len(dr_res['sources'])})"):
                for src in dr_res["sources"]:
                    if _is_safe_url(src.get("uri", "")):
                        st.markdown(f"- [{html.escape(src['title'])}]({src['uri']})")

        drc1, drc2 = st.columns(2)
        with drc1:
            dr_bytes, dr_fname, dr_mime = build_downloadable_artifact(dr_res["topic"], dr_res["report"], "DOCX")
            st.download_button(
                "SCARICA REPORT (.DOCX)",
                data=dr_bytes,
                file_name=dr_fname,
                mime=dr_mime,
                use_container_width=True,
                key="dl_dr_docx",
            )
        with drc2:
            if st.button("INVIA REPORT IN NEURAL CHAT", use_container_width=True, key="push_dr_chat"):
                update_chat_title_if_needed(active_chat, f"Research: {dr_res['topic']}")
                active_chat["messages"].append({"role": "user", "content": f"Deep Research: {dr_res['topic']}", "attachments": []})
                active_chat["messages"].append({"role": "assistant", "content": dr_res["report"]})
                st.success("Report inviato in NEURAL CHAT.")

with tab_image_gen:
    st.subheader("Image Studio // Genera & Modifica Immagini con AI")
    st.caption(
        "Crea immagini da zero oppure carica un'immagine di partenza per modificarla/trasformarla con prompt."
    )

    ref_img_file = st.file_uploader(
        "Immagine di riferimento opzionale (per Image-to-Image / Editing)",
        type=["png", "jpg", "jpeg", "webp"],
        key="img_studio_ref_upload",
    )

    img_prompt = st.text_area(
        "Descrizione dell'immagine o della modifica (Prompt)",
        placeholder="Es. Un'auto sportiva al tramonto sul lungomare con luci calde / Oppure: trasforma la foto caricata in stile cyberpunk...",
        height=100,
        key="img_studio_prompt",
    )

    ic1, ic2, ic3 = st.columns([2, 1, 1])
    img_model_label = ic1.selectbox("Modello Immagini", list(IMAGE_MODELS.keys()), index=0)
    img_aspect = ic2.selectbox("Formato (Aspect Ratio)", ["1:1", "16:9", "9:16", "4:3", "3:4"], index=0)
    with ic3:
        st.write("")
        st.write("")
        gen_img_clicked = st.button("GENERA IMMAGINE", use_container_width=True, key="btn_gen_img")

    if IMAGE_MODELS[img_model_label] == "image:custom":
        st.session_state.image_custom_model = st.text_input(
            "Custom Image Model Slug",
            value=st.session_state.image_custom_model,
            placeholder="gemini-nano-banana-3",
            key="img_custom_slug_input",
        )

    if gen_img_clicked:
        if not clean_key:
            st.warning("ACCESS DENIED: enter your Gemini API Key in the sidebar first.")
        elif not img_prompt.strip():
            st.warning("Scrivi prima una descrizione per l'immagine da generare.")
        else:
            img_anim = st.empty()
            img_anim.markdown(thinking_dots_html("Generazione immagine in corso..."), unsafe_allow_html=True)
            try:
                client = get_client(clean_key)
                st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                ref_tuple = (
                    (ref_img_file.getvalue(), ref_img_file.type or "image/png")
                    if ref_img_file is not None
                    else None
                )
                imgs, img_notes = generate_ai_image(
                    client,
                    IMAGE_MODELS[img_model_label],
                    img_prompt.strip(),
                    aspect_ratio=img_aspect,
                    reference_image=ref_tuple,
                )
                if imgs:
                    for item_img in imgs:
                        st.session_state.generated_images.insert(
                            0,
                            {
                                "bytes": item_img["bytes"],
                                "mime_type": item_img["mime_type"],
                                "name": item_img["name"],
                                "prompt": img_prompt.strip(),
                                "aspect": img_aspect,
                                "time": _format_italian_dt(),
                                "notes": img_notes,
                            },
                        )
                    st.success("Immagine generata!")
                else:
                    st.warning(
                        img_notes
                        or "Il modello non ha restituito file immagine con questa chiave/modello. Prova 'Gemini 2.5 Flash Image' o controlla che l'API Gemini abbia la generazione immagini abilitata."
                    )
            except Exception as e:
                error_text = str(e)
                if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                    st.error("QUOTA LIMIT [429]: attendi qualche secondo e riprova.")
                else:
                    st.error(f"Errore generazione immagine: {error_text}")
            finally:
                img_anim.empty()

    if st.session_state.generated_images:
        if st.button("SVUOTA GALLERIA IMMAGINI", key="clear_img_gallery"):
            st.session_state.generated_images = []
            st.rerun()

        for g_idx, g_item in enumerate(st.session_state.generated_images):
            st.markdown(
                f"""
                <div class="gemini-info-box">
                    <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">RENDER #{len(st.session_state.generated_images) - g_idx} // {html.escape(g_item['aspect'])} // {html.escape(g_item['time'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.image(g_item["bytes"], caption=g_item["prompt"], use_container_width=True)
            if g_item.get("notes"):
                st.caption(g_item["notes"])

            dl_col, chat_col = st.columns(2)
            with dl_col:
                st.download_button(
                    "SCARICA IMMAGINE",
                    data=g_item["bytes"],
                    file_name=g_item["name"],
                    mime=g_item["mime_type"],
                    key=f"dl_gen_img_{g_idx}",
                    use_container_width=True,
                )
            with chat_col:
                if st.button("INVIA IN NEURAL CHAT", key=f"send_gen_img_{g_idx}", use_container_width=True):
                    update_chat_title_if_needed(active_chat, f"Img: {g_item['prompt']}")
                    active_chat["messages"].append(
                        {
                            "role": "user",
                            "content": f"Immagine generata: {g_item['prompt']}",
                            "attachments": [
                                {
                                    "kind": "image",
                                    "name": g_item["name"],
                                    "mime_type": g_item["mime_type"],
                                    "bytes": g_item["bytes"],
                                }
                            ],
                        }
                    )
                    st.success("Immagine aggiunta a NEURAL CHAT.")

with tab_music_studio:
    st.subheader("Music Studio // Le Migliori AI per Generare Canzoni")
    st.caption(
        "Genera testi completi, tag `[Verse]/[Chorus]`, prompt di stile ottimizzati per Suno v6, "
        "ElevenLabs Music, MiniMax Music 3.0, Mureka e Stable Audio, oppure apri direttamente i portali AI musicali."
    )

    with st.expander("Piattaforme & Modelli AI Musicali Consigliati", expanded=True):
        p_cols = st.columns(2)
        for idx_p, plat in enumerate(AI_MUSIC_PLATFORMS):
            with p_cols[idx_p % 2]:
                st.markdown(
                    f"""
                    <div class="gemini-info-box">
                        <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8; font-weight:600;">
                            {html.escape(plat['name'])} · {html.escape(plat['badge'])}
                        </div>
                        <div style="font-size:0.84rem; margin-top:0.3rem; color:#e3e3e3;">
                            {html.escape(plat['desc'])}
                        </div>
                        <div style="margin-top:0.45rem;">
                            <a href="{plat['url']}" target="_blank" style="color:#8ab4f8; font-size:0.8rem;">Apri {html.escape(plat['name'])} ↗</a>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    m_col1, m_col2, m_col3 = st.columns([2, 1.5, 1.5])
    song_platform = m_col1.selectbox(
        "AI Target / Formato Prompt",
        [p["name"] for p in AI_MUSIC_PLATFORMS] + ["Universale (Suno / ElevenLabs / MiniMax / Mureka)"],
        index=0,
        key="music_target_platform",
    )
    song_genre = m_col2.selectbox(
        "Genere Musicale",
        [
            "Trap / Hip-Hop Italiano",
            "Pop / Synth-Pop",
            "Indie Rock / Alternative",
            "EDM / House / Techno",
            "Lo-Fi / Chillhop",
            "R&B / Soul",
            "Cinematic / Epic Orchestral",
            "Acoustic / Folk",
        ],
        index=0,
        key="music_genre_select",
    )
    song_vocals = m_col3.selectbox(
        "Voce / Strumentale",
        [
            "Voce maschile cantata + rap",
            "Voce femminile melodica",
            "Duetto / Coro potente",
            "Solo strumentale (No voce)",
        ],
        index=0,
        key="music_vocals_select",
    )

    s_col1, s_col2, s_col3 = st.columns([2, 1, 1])
    song_title = s_col1.text_input(
        "Titolo canzone (opzionale)",
        placeholder="Es. Luci su Milano / Notte Senza Fine",
        key="music_title_input",
    )
    song_mood = s_col2.text_input(
        "Mood / Vibe",
        value="Energetico, notturno, malinconico",
        key="music_mood_input",
    )
    song_bpm = s_col3.number_input(
        "BPM",
        min_value=60,
        max_value=200,
        value=120,
        step=2,
        key="music_bpm_input",
    )

    song_lang = st.selectbox(
        "Lingua del testo",
        ["Italian", "English", "Spanish", "French", "German", "Instrumental"],
        index=0,
        key="music_lang_select",
    )
    song_idea = st.text_area(
        "Idea, storia o testo da trasformare in canzone",
        placeholder="Es. Parla di una corsa in auto a mezzanotte dopo una vittoria, con ritornello super orecchiabile...",
        height=95,
        key="music_idea_input",
    )

    gen_song_clicked = st.button("GENERA TESTO, STYLE TAGS & PROMPT CANZONE", use_container_width=True, key="btn_gen_song")

    if gen_song_clicked:
        if not has_any_provider_key:
            st.warning("ACCESS DENIED: inserisci una API Key (es. Gemini, Groq, OpenRouter) nella sidebar per generare la canzone.")
        elif not song_idea.strip() and not song_title.strip():
            st.warning("Scrivi almeno un'idea o un titolo per la canzone.")
        else:
            song_anim = st.empty()
            song_anim.markdown(thinking_dots_html("Sto componendo testo e prompt musicale..."), unsafe_allow_html=True)
            try:
                client = get_client(clean_key) if clean_key else None
                st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                song_pkg = build_ai_song_package(
                    client=client,
                    model_id=active_model_id,
                    platform_name=song_platform,
                    title_hint=song_title,
                    genre=song_genre,
                    mood=song_mood,
                    bpm=int(song_bpm),
                    vocals=song_vocals,
                    language=song_lang,
                    idea_or_lyrics=song_idea.strip() or f"Canzone a tema {song_title.strip()}",
                )
                st.session_state.generated_songs.insert(0, song_pkg)
                st.success("Pacchetto canzone generato!")
            except Exception as e:
                st.error(f"Errore generazione canzone: {e}")
            finally:
                song_anim.empty()

    if st.session_state.generated_songs:
        if st.button("SVUOTA CANZONI SALVATE", key="clear_songs_btn"):
            st.session_state.generated_songs = []
            st.rerun()

        for idx_s, s_item in enumerate(st.session_state.generated_songs):
            st.markdown(
                f"""
                <div class="gemini-info-box">
                    <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">
                        TRACK #{len(st.session_state.generated_songs) - idx_s} // {html.escape(s_item['title'])} // {html.escape(s_item['platform'])} // {s_item['bpm']} BPM // {html.escape(s_item['time'])}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(s_item["content"])
            sc1, sc2 = st.columns(2)
            with sc1:
                safe_fname = re.sub(r"[^a-zA-Z0-9_-]+", "_", s_item["title"]).strip("_") or "canzone_ai"
                st.download_button(
                    "SCARICA TESTO & PROMPT (.TXT)",
                    data=s_item["content"],
                    file_name=f"{safe_fname}.txt",
                    mime="text/plain",
                    key=f"dl_song_{idx_s}",
                    use_container_width=True,
                )
            with sc2:
                if st.button("INVIA IN NEURAL CHAT", key=f"send_song_{idx_s}", use_container_width=True):
                    update_chat_title_if_needed(active_chat, f"Canzone: {s_item['title']}")
                    active_chat["messages"].append({
                        "role": "user",
                        "content": f"Canzone generata ({s_item['platform']}): {s_item['title']}",
                        "attachments": [],
                    })
                    active_chat["messages"].append({
                        "role": "assistant",
                        "content": s_item["content"],
                    })
                    st.success("Canzone inviata in NEURAL CHAT.")

with tab_code_canvas:
    st.subheader("Code Interpreter, Canvas & File Generator")
    st.caption(
        "Esegui codice Python in sandbox per calcoli e grafici, visualizza anteprime HTML/JS live o esporta documenti Word/PDF/CSV."
    )

    tool_mode = st.radio(
        "Strumento",
        ["Python Code Interpreter (Calcoli & Grafici)", "Canvas Live Preview (HTML/CSS/JS)", "Document & File Generator (.DOCX/.PDF/.CSV)"],
        horizontal=True,
        key="code_canvas_mode",
    )

    if tool_mode.startswith("Python"):
        py_code = st.text_area(
            "Codice Python (usa print() per output, assegna a `result` o `chart_data` per grafici)",
            value="import math\ndati = [round(math.sin(x/2)*10 + 15, 2) for x in range(12)]\nresult = f'Media: {sum(dati)/len(dati):.2f}, Max: {max(dati)}'\nchart_data = dati\nprint(result)",
            height=160,
            key="py_sandbox_input",
        )
        if st.button("ESEGUI CODICE PYTHON", use_container_width=True, key="btn_run_py"):
            st.session_state.sandbox_output = run_python_sandbox(py_code)

        sb_res = st.session_state.sandbox_output
        if isinstance(sb_res, dict):
            if not sb_res.get("ok"):
                st.error(sb_res.get("error", "Errore di esecuzione."))
            else:
                if sb_res.get("stdout"):
                    st.code(sb_res["stdout"], language="text")
                if sb_res.get("result") is not None:
                    st.success(f"Risultato: {sb_res['result']}")
                if sb_res.get("chart_data") is not None:
                    st.line_chart(sb_res["chart_data"], height=220)

    elif tool_mode.startswith("Canvas"):
        st.session_state.canvas_code = st.text_area(
            "Codice HTML / CSS / JavaScript",
            value=st.session_state.canvas_code,
            height=180,
            key="canvas_editor_area",
        )
        c_prev1, c_prev2 = st.columns(2)
        with c_prev1:
            st.download_button(
                "SCARICA PAGINA (.HTML)",
                data=st.session_state.canvas_code.encode("utf-8"),
                file_name="canvas_preview.html",
                mime="text/html",
                use_container_width=True,
                key="dl_canvas_html",
            )
        with c_prev2:
            if st.button("CARICA ULTIMO BLOCCO CODICE DALLA CHAT", use_container_width=True, key="load_code_from_chat"):
                code_match = re.search(r"```(?:html|xml|javascript|js)?\n(.*?)```", last_assistant_msg, re.DOTALL | re.IGNORECASE)
                if code_match:
                    st.session_state.canvas_code = code_match.group(1).strip()
                    st.rerun()
                else:
                    st.info("Nessun blocco di codice trovato nell'ultima risposta della chat.")
        st.markdown("**Anteprima Live:**")
        components.html(st.session_state.canvas_code, height=320, scrolling=True)

    else:
        doc_title = st.text_input("Titolo del documento", value="Relazione Progetto", key="doc_gen_title")
        doc_body = st.text_area(
            "Contenuto (puoi incollare testo o tabelle con | colonna1 | colonna2 | per CSV)",
            value=last_assistant_msg or "Scrivi qui il contenuto da esportare...",
            height=180,
            key="doc_gen_body",
        )
        doc_fmt = st.selectbox("Formato di esportazione", ["DOCX", "PDF", "CSV", "MD", "HTML", "TXT"], index=0, key="doc_gen_fmt")
        d_bytes, d_name, d_mime = build_downloadable_artifact(doc_title, doc_body, doc_fmt)
        st.download_button(
            f"GENERA E SCARICA {d_name}",
            data=d_bytes,
            file_name=d_name,
            mime=d_mime,
            use_container_width=True,
            key="btn_dl_custom_doc",
        )

with tab_wiki:
    st.subheader("Wikipedia // Knowledge Lookup")
    st.caption(
        "Cerca un argomento su Wikipedia nella lingua selezionata o in italiano e invialo in chat "
        "per analizzarlo o riassumerlo."
    )

    w_col1, w_col2 = st.columns([3, 1])
    wiki_query = w_col1.text_input(
        "Argomento o titolo Wikipedia",
        placeholder="Es. Leonardo da Vinci, Buco nero, Alan Turing...",
    )
    wiki_lang_options = ["Auto / Lingua Attiva"] + sorted(LANGUAGE_WIKI_CODES.keys())
    wiki_lang_choice = w_col2.selectbox("Edizione Wikipedia", wiki_lang_options, index=0)

    if st.button("CERCA SU WIKIPEDIA", use_container_width=True):
        wiki_anim = st.empty()
        wiki_anim.markdown(thinking_dots_html("Ricerca su Wikipedia in corso..."), unsafe_allow_html=True)
        try:
            target_wiki_lang = (
                _resolve_wiki_lang(language_choice, wiki_query)
                if wiki_lang_choice == "Auto / Lingua Attiva"
                else LANGUAGE_WIKI_CODES.get(wiki_lang_choice, "it")
            )
            res = search_wikipedia(wiki_query, lang=target_wiki_lang)
            if res.get("ok"):
                st.session_state.wiki_result = res
                st.session_state.wiki_error = ""
            else:
                st.session_state.wiki_result = None
                st.session_state.wiki_error = res.get("error", "Errore sconosciuto.")
        finally:
            wiki_anim.empty()

    if st.session_state.wiki_error:
        st.warning(st.session_state.wiki_error)

    w_res = st.session_state.wiki_result
    if isinstance(w_res, dict) and w_res.get("ok"):
        st.markdown(
            f"""
            <div class="gemini-info-box">
                <div class="gemini-subtitle" style="margin-top:0; color:#8ab4f8;">WIKIPEDIA // {html.escape(w_res['lang'].upper())}.WIKIPEDIA.ORG</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        info_left, info_right = st.columns([3, 1] if w_res.get("thumbnail") else [1, 0.01])
        with info_left:
            st.markdown(f"### {w_res['title']}")
            if w_res.get("description"):
                st.caption(w_res["description"])
            st.write(w_res["extract"])
            if _is_safe_url(w_res.get("url", "")):
                st.markdown(f"[Apri voce su Wikipedia]({w_res['url']})")
        if w_res.get("thumbnail") and _is_safe_url(w_res["thumbnail"]):
            with info_right:
                st.image(w_res["thumbnail"], caption=w_res["title"], use_container_width=True)

        if st.button("INVIA IN CHAT E ANALIZZA CON AI", use_container_width=True):
            if not has_any_provider_key:
                st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
            else:
                wiki_prompt = (
                    f"Analizza e riassumi in modo chiaro e strutturato questa voce di Wikipedia:\n"
                    f"Titolo: {w_res['title']}\n"
                    f"Fonte: {w_res['url']}\n"
                    f"Estratto: {w_res['extract']}"
                )
                run_assistant_turn(
                    active_chat,
                    wiki_prompt,
                    [],
                    clean_key,
                    active_model_id,
                    memory_turns,
                    system_instruction,
                    temperature,
                    language_choice,
                )

with tab_tracker:
    st.subheader("Price Tracker // ASIN & Keepa Hub")
    st.caption(
        "Enter product name, current price, target, and optional Amazon link/ASIN to build a Keepa link "
        "and track price history."
    )

    with st.form("add_tracker_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        prod_name = c1.text_input("Product", placeholder="e.g. NVMe SSD 1TB")
        prod_link_or_asin = c2.text_input(
            "Amazon URL or ASIN (optional)",
            placeholder="[https://www.amazon.it/dp/B0](https://www.amazon.it/dp/B0)... or B0...",
        )
        target_price = c3.number_input("Target (€)", min_value=0.5, max_value=20000.0, value=99.0, step=1.0)

        t_col1, t_col2 = st.columns([2, 1])
        current_price = t_col1.number_input("Current price (€)", min_value=0.0, max_value=20000.0, value=0.0, step=0.5)
        keepa_domain = t_col2.selectbox(
            "Keepa Store",
            options=[("Amazon.it (8)", 8), ("Amazon.com (1)", 1), ("Amazon.de (3)", 3)],
            format_func=lambda x: x[0],
        )
        submitted_track = st.form_submit_button("SAVE / UPDATE PRICE")

    if submitted_track:
        if not prod_name.strip():
            st.warning("Enter a product name.")
        elif current_price <= 0:
            st.warning("Enter a current price greater than 0 €.")
        else:
            key_id = prod_name.strip()
            now_str = _now_local().strftime("%d/%m %H:%M")
            detected_asin = extract_asin(prod_link_or_asin)
            keepa_link = build_keepa_url(detected_asin, keepa_domain[1])

            if key_id not in st.session_state.price_items:
                st.session_state.price_items[key_id] = {
                    "url": prod_link_or_asin.strip(),
                    "asin": detected_asin,
                    "keepa_url": keepa_link,
                    "target": float(target_price),
                    "history": [],
                }
            else:
                st.session_state.price_items[key_id]["target"] = float(target_price)
                if prod_link_or_asin.strip():
                    st.session_state.price_items[key_id]["url"] = prod_link_or_asin.strip()
                if detected_asin:
                    st.session_state.price_items[key_id]["asin"] = detected_asin
                    st.session_state.price_items[key_id]["keepa_url"] = keepa_link

            st.session_state.price_items[key_id]["history"].append({"data": now_str, "prezzo": float(current_price)})
            st.success(f"Saved {key_id}: {current_price:.2f} €.")

    all_prod_names = list(st.session_state.price_items.keys())
    only_hit_target = st.checkbox("Target reached only", value=False)

    visible_prod_names = []
    for p in all_prod_names:
        if filter_query and filter_query not in p.lower():
            continue
        p_info = st.session_state.price_items[p]
        p_hist = p_info.get("history") or []
        if not p_hist:
            continue
        p_latest = p_hist[-1]["prezzo"]
        if only_hit_target and p_latest > p_info["target"]:
            continue
        visible_prod_names.append(p)

    if not all_prod_names:
        st.info("No tracked products yet.")
    elif not visible_prod_names:
        st.info("No products match the active filters.")
    else:
        selected_prod = st.selectbox("Select product", visible_prod_names)
        item = st.session_state.price_items[selected_prod]
        hist = item["history"]
        prices = [row["prezzo"] for row in hist]
        latest_price = prices[-1]
        min_price = min(prices)
        max_price = max(prices)
        avg_price = sum(prices) / len(prices)
        target = item["target"]
        diff_target = latest_price - target
        pct_vs_avg = ((latest_price - avg_price) / avg_price * 100) if avg_price > 0 else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("CURRENT", f"{latest_price:.2f} €")
        k2.metric("TARGET", f"{target:.2f} €", delta=f"{diff_target:+.2f} €")
        k3.metric("MIN / MAX", f"{min_price:.0f} / {max_price:.0f} €")
        k4.metric("VS AVG", f"{pct_vs_avg:+.1f}%")

        if latest_price <= target:
            st.success(f"Target hit ({latest_price:.2f} € <= {target:.2f} €).")
        else:
            st.info(f"Above target by {diff_target:.2f} € (recorded average: {avg_price:.2f} €).")

        info_cols = st.columns(2)
        if item.get("asin"):
            info_cols[0].markdown(f"**ASIN:** `{item['asin']}`")
        if item.get("keepa_url") and _is_safe_url(item["keepa_url"]):
            info_cols[1].markdown(f"**Keepa:** [Open Keepa chart]({item['keepa_url']})")
        elif item.get("url"):
            info_cols[0].markdown(f"**Link/Ref:** `{item['url']}`")

        st.line_chart({row["data"]: row["prezzo"] for row in hist}, height=215)

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("ANALYZE WITH AI", use_container_width=True):
                if not has_any_provider_key:
                    st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
                else:
                    tr_anim = st.empty()
                    tr_anim.markdown(thinking_dots_html("Sto analizzando il prezzo..."), unsafe_allow_html=True)
                    try:
                        advice_prompt = (
                            f"Analyze product '{selected_prod}' (ASIN: {item.get('asin') or 'n/a'}): "
                            f"current price {latest_price:.2f} €, target {target:.2f} €, "
                            f"min {min_price:.2f} €, max {max_price:.2f} €, avg {avg_price:.2f} €, "
                            f"history {hist}. Is it worth buying now or waiting?"
                        )
                        update_chat_title_if_needed(active_chat, f"Tracker: {selected_prod}")
                        active_chat["messages"].append({"role": "user", "content": advice_prompt})
                        client = get_client(clean_key) if clean_key else None
                        st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                        reply = "".join(
                            generate_stream(
                                client,
                                active_model_id,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                                raw_messages=active_chat["messages"][-memory_turns:],
                            )
                        ) or "No response."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Analysis added to NEURAL CHAT.")
                    except Exception as e:
                        st.error(f"Error: {e}")
                    finally:
                        tr_anim.empty()
        with col_b:
            if st.button("REMOVE", use_container_width=True):
                del st.session_state.price_items[selected_prod]
                st.rerun()

        if len(all_prod_names) >= 2:
            st.divider()
            cmp1, cmp2 = st.columns(2)
            p_a = cmp1.selectbox("Product A", all_prod_names, index=0, key="cmp_a")
            p_b = cmp2.selectbox("Product B", all_prod_names, index=1, key="cmp_b")
            if st.button("COMPARE A vs B", use_container_width=True):
                if not has_any_provider_key:
                    st.warning("ACCESS DENIED: enter an API Key or configure a local model first.")
                elif p_a == p_b:
                    st.warning("Select two different products.")
                else:
                    cmp_anim = st.empty()
                    cmp_anim.markdown(thinking_dots_html("Sto confrontando i prodotti..."), unsafe_allow_html=True)
                    try:
                        info_a = st.session_state.price_items[p_a]
                        info_b = st.session_state.price_items[p_b]
                        cmp_prompt = (
                            f"Compare with a concise table (pros, cons, value for money):\n"
                            f"- {p_a}: current {info_a['history'][-1]['prezzo']:.2f} €, target {info_a['target']:.2f} €\n"
                            f"- {p_b}: current {info_b['history'][-1]['prezzo']:.2f} €, target {info_b['target']:.2f} €"
                        )
                        update_chat_title_if_needed(active_chat, f"VS: {p_a} / {p_b}")
                        active_chat["messages"].append({"role": "user", "content": cmp_prompt})
                        client = get_client(clean_key) if clean_key else None
                        st.session_state.last_call_time = _now_local().strftime("%H:%M:%S")
                        reply = "".join(
                            generate_stream(
                                client,
                                active_model_id,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                                raw_messages=active_chat["messages"][-memory_turns:],
                            )
                        ) or "No response."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Comparison added to NEURAL CHAT.")
                    except Exception as e:
                        st.error(f"Error: {e}")
                    finally:
                        cmp_anim.empty()