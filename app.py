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
    "Nano Banana 2.1": "gemini-nano-banana-2.1",
    "Nano Banana 2": "gemini-3.1-flash-image",
    "Nano Banana 2 Lite": "gemini-3.1-flash-lite-image",
    "Gemini 2.5 Flash Image": "gemini-2.5-flash-image",
    "Nano Banana Pro": "gemini-3-pro-image",
    "Custom Image Model Slug": "image:custom",
}

IMAGE_MODEL_FALLBACK_ORDER = [
    "gemini-nano-banana-3",
    "gemini-nano-banana-2.1",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-2.5-flash-image",
    "gemini-3-pro-image",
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
    "Auto": "gemini-4-hydrogen",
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


def _extract_domain(url: str) -> str:
    if not _is_safe_url(url):
        return ""
    host = (urllib.parse.urlparse(url.strip()).netloc or "").lower()
    return host[4:] if host.startswith("www.") else host


def _try_scrape_price_from_url(url: str) -> tuple[float | None, str]:
    """Prova a leggere un prezzo in EUR/USD da qualunque URL pubblico; restituisce (prezzo, nota)."""
    if not _is_safe_url(url):
        return None, "URL non valido"
    try:
        raw_page = _http_get_text(url.strip(), timeout=4)
        # Cerca meta tag o JSON-LD price se presenti
        meta_match = re.search(
            r'(?:property|name|itemprop)=["\'](?:product:price:amount|price|og:price:amount)["\'][^>]*content=["\']([0-9]+(?:[.,][0-9]{1,2})?)["\']',
            raw_page,
            flags=re.IGNORECASE,
        )
        if meta_match:
            val = float(meta_match.group(1).replace(",", "."))
            if 0 < val < 100000:
                return val, "Rilevato da meta tag pagina"

        clean_txt = _clean_html_text(raw_page)
        price_matches = re.findall(
            r'(?:€|EUR|\$)\s*([0-9]{1,5}(?:[.,][0-9]{2})?)|([0-9]{1,5}(?:[.,][0-9]{2})?)\s*(?:€|EUR)',
            clean_txt,
            flags=re.IGNORECASE,
        )
        candidates: list[float] = []
        for m1, m2 in price_matches:
            raw_num = (m1 or m2 or "").strip()
            if not raw_num:
                continue
            # Gestione separatore migliaia vs decimali
            if "," in raw_num and "." in raw_num:
                norm = raw_num.replace(".", "").replace(",", ".")
            elif "," in raw_num:
                parts = raw_num.split(",")
                norm = f"{parts[0].replace('.', '')}.{parts[1]}" if len(parts[1]) <= 2 else raw_num.replace(",", "")
            else:
                norm = raw_num
            try:
                fval = float(norm)
                if 0.5 <= fval <= 50000:
                    candidates.append(fval)
            except ValueError:
                pass
        if candidates:
            return candidates[0], "Rilevato dal testo pagina"
        return None, "Prezzo non rilevato automaticamente (inseriscilo a mano)"
    except Exception as exc:
        return None, f"Sito protetto o non raggiungibile ({type(exc).__name__})"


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

div[data-testid="stAppViewContainer"] {
    flex-direction: row-reverse !important;
}

section[data-testid="stSidebar"] {
    background-color: #1e1f20;
    border-left: 1px solid #2c2e31;
    border-right: none !important;
}

.main .block-container {
    max-width: 980px;
    padding-top: 1rem;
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

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif;
    font-weight: 600;
    color: #9aa0a6 !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.4px;
}

.gemini-header {
    max-width: 980px;
    margin: 0 auto 0.85rem auto;
    background-color: var(--gem-surface);
    border: 1px solid #2e3136;
    padding: 0.8rem 1.1rem;
    border-radius: 18px;
}

.gemini-brand-row {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.gemini-brand-logo {
    width: 24px;
    height: 24px;
    object-fit: contain;
    border-radius: 50%;
    flex: 0 0 24px;
}

.gemini-brand-glyph {
    font-size: 1.35rem;
    line-height: 1;
    color: var(--gem-blue);
}

.gemini-title {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif;
    font-size: 1.35rem;
    font-weight: 500;
    letter-spacing: -0.2px;
    line-height: 1.15;
    margin: 0;
    color: var(--gem-text);
}

.gemini-subtitle {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.78rem;
    color: var(--gem-muted);
    margin-top: 0.2rem;
    word-break: break-word;
}

.gemini-info-box {
    background-color: var(--gem-surface);
    border: 1px solid #2e3136;
    border-left: 3px solid var(--gem-blue-bright);
    border-radius: 14px;
    padding: 0.8rem 1rem;
    margin: 0.6rem 0 0.85rem 0;
}

.gemini-composer-shell {
    background-color: #1e1f20;
    border: 1px solid #2f3136;
    border-radius: 24px;
    padding: 0.55rem 0.8rem 0.55rem 0.8rem;
    margin-top: 0.6rem;
    margin-bottom: 0.4rem;
}

.gemini-composer-top-row {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    margin-bottom: 0.1rem;
}

.gemini-expand-icon {
    color: #9aa0a6;
    font-size: 0.85rem;
    line-height: 1;
    padding: 2px 4px;
    user-select: none;
}

div[data-testid="stChatMessage"] {
    background-color: var(--gem-surface);
    border: 1px solid #2b2d31;
    border-radius: 18px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.75rem;
    align-items: center !important;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    background-color: #181a1d;
}

div[data-testid="stChatMessage"] > div:first-child,
div[data-testid="stChatMessage"] > div:first-child > div,
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"],
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] > div {
    width: 34px !important;
    height: 34px !important;
    min-width: 34px !important;
    min-height: 34px !important;
    max-width: 34px !important;
    max-height: 34px !important;
    flex: 0 0 34px !important;
    border-radius: 50% !important;
    overflow: hidden !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}

div[data-testid="stChatMessage"] img:not([data-testid="stImage"] img):not([alt]),
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] img {
    width: 34px !important;
    height: 34px !important;
    min-width: 34px !important;
    min-height: 34px !important;
    max-width: 34px !important;
    max-height: 34px !important;
    object-fit: cover !important;
    border-radius: 50% !important;
    display: block !important;
}

.stButton > button, .stDownloadButton > button {
    font-family: 'Google Sans', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
    color: var(--gem-text) !important;
    background-color: #282a2c !important;
    border: 1px solid #3c4043 !important;
    border-radius: 999px !important;
    min-height: 2.2rem;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background-color: #33363b !important;
    color: #ffffff !important;
    border-color: #5f6368 !important;
}

button[data-testid="stBaseButton-primary"],
div.gem-send-btn .stButton > button {
    background-color: #4c8df6 !important;
    border: none !important;
    color: #0b1426 !important;
    font-weight: 700 !important;
    border-radius: 50% !important;
    width: 38px !important;
    height: 38px !important;
    min-width: 38px !important;
    min-height: 38px !important;
    padding: 0 !important;
}

button[data-testid="stBaseButton-primary"]:hover,
div.gem-send-btn .stButton > button:hover {
    background-color: #6ea4f9 !important;
    color: #0b1426 !important;
}

div.gem-plus-btn .stButton > button {
    background-color: transparent !important;
    border: none !important;
    color: #e3e3e3 !important;
    font-size: 1.35rem !important;
    font-weight: 400 !important;
    min-height: 36px !important;
    padding: 0 6px !important;
}

div.gem-plus-btn .stButton > button:hover {
    background-color: rgba(255, 255, 255, 0.08) !important;
    border-radius: 50% !important;
}

div.gem-composer-input div[data-testid="stTextInput"] input {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
    font-size: 0.96rem !important;
    color: #e3e3e3 !important;
}

div.gem-composer-input div[data-testid="stTextInput"] input:focus {
    border: none !important;
    box-shadow: none !important;
}

div.gem-auto-select div[data-baseweb="select"] > div {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: #e3e3e3 !important;
    font-size: 0.85rem !important;
}

@media (max-width: 768px) {
    .main .block-container {
        padding-top: 0.85rem;
        padding-bottom: 2rem;
        padding-left: 0.75rem;
        padding-right: 0.75rem;
    }
    .gemini-composer-shell {
        border-radius: 20px;
        padding: 0.5rem 0.65rem;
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


def make_chat(title: str = "Nuova chat") -> dict:
    return {
        "id": _now_local().strftime("%Y%m%d%H%M%S%f"),
        "title": title,
        "messages": [],
    }


if "chats" not in st.session_state or not st.session_state.chats:
    first = make_chat("Nuova chat")
    st.session_state.chats = [first]
    st.session_state.active_chat_id = first["id"]

if "plus_menu_open" not in st.session_state:
    st.session_state.plus_menu_open = False

if "plus_active_tool" not in st.session_state:
    st.session_state.plus_active_tool = ""

if "composer_draft_text" not in st.session_state:
    st.session_state.composer_draft_text = ""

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
    st.session_state.selected_model_label = "Auto"


def _sync_model_from_bar() -> None:
    st.session_state.selected_model_label = st.session_state.composer_model_select


def _sync_model_from_sidebar() -> None:
    st.session_state.selected_model_label = st.session_state.sidebar_model_select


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
    if chat["title"].startswith("Nuova chat") and prompt_text.strip():
        clean = " ".join(prompt_text.strip().split())
        chat["title"] = (clean[:26] + "…") if len(clean) > 26 else clean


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
                if "image" in mime:
                    ext = "jpg" if "jpeg" in mime else ("webp" if "webp" in mime else "png")
                    images.append({
                        "bytes": raw_data,
                        "mime_type": mime,
                        "name": f"gemini_img_{_now_local().strftime('%Y%m%d_%H%M%S')}_{idx + 1}.{ext}",
                    })
            elif getattr(part, "text", None):
                notes.append(part.text.strip())

    return images, notes


def _build_image_config(aspect_ratio: str = "1:1", image_size: str = "Auto") -> types.GenerateContentConfig:
    img_cfg_kwargs: dict = {}
    if aspect_ratio:
        img_cfg_kwargs["aspect_ratio"] = aspect_ratio
    if image_size and image_size != "Auto":
        img_cfg_kwargs["image_size"] = image_size
    img_cfg = types.ImageConfig(**img_cfg_kwargs) if (img_cfg_kwargs and hasattr(types, "ImageConfig")) else None
    if img_cfg is not None:
        return types.GenerateContentConfig(
            response_modalities=["IMAGE", "TEXT"],
            image_config=img_cfg,
            temperature=0.7,
        )
    return types.GenerateContentConfig(
        response_modalities=["IMAGE", "TEXT"],
        temperature=0.7,
    )


def generate_ai_image(
    client: genai.Client,
    image_model_id: str,
    prompt: str,
    aspect_ratio: str = "1:1",
    reference_image: tuple[bytes, str] | None = None,
    image_size: str = "Auto",
) -> tuple[list[dict], str]:
    clean_prompt = prompt.strip()
    full_prompt = f"Generate an image: {clean_prompt}"
    contents_payload = (
        [
            types.Part.from_bytes(data=reference_image[0], mime_type=reference_image[1]),
            types.Part.from_text(text=f"Edit or transform this image: {clean_prompt}"),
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
            cfg = _build_image_config(aspect_ratio=aspect_ratio, image_size=image_size)
            response = client.models.generate_content(
                model=slug,
                contents=contents_payload,
                config=cfg,
            )
            images, notes = _extract_images_from_response(response)
            if images:
                return images, "\n".join(notes).strip()
            if notes:
                last_notes = "\n".join(notes).strip()

            # Secondo tentativo esplicito con solo IMAGE se il modello ha restituito solo testo
            cfg_img_only = types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                temperature=0.7,
            )
            response2 = client.models.generate_content(
                model=slug,
                contents=contents_payload,
                config=cfg_img_only,
            )
            images2, notes2 = _extract_images_from_response(response2)
            if images2:
                return images2, "\n".join(notes2).strip()
            if notes2:
                last_notes = "\n".join(notes2).strip()
        except Exception as err:
            last_err = err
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
    st.session_state.selected_model_label = "Auto"

with st.sidebar:
    sb_top1, sb_top2 = st.columns([5, 1])
    with sb_top1:
        st.markdown(
            f'<div class="gemini-brand-row">{header_icon_html}<span class="gemini-title">Gemini</span></div>',
            unsafe_allow_html=True,
        )
    with sb_top2:
        filter_toggle = st.button("⏷", key="sb_filter_toggle", help="Filtra chat e strumenti")

    filter_query = ""
    if filter_toggle or st.session_state.get("sb_filter_open", False):
        st.session_state.sb_filter_open = True
        filter_query = st.text_input(
            "Filtra chat o strumenti",
            placeholder="Cerca...",
            label_visibility="collapsed",
        ).strip().lower()

    if st.button("✎  Nuova chat", use_container_width=True, key="sb_new_chat"):
        new_c = make_chat("Nuova chat")
        st.session_state.chats.insert(0, new_c)
        st.session_state.active_chat_id = new_c["id"]
        st.rerun()

    sb_tool = st.radio(
        "Sezione",
        [
            "Chat",
            "Raccolta (Immagini & File)",
            "Pianificato (Tracker & Research)",
            "Personalizza (API, Modelli & Stile)",
            "Altro (Musica, Code & Wiki)",
        ],
        label_visibility="collapsed",
        key="sb_nav_section",
    )

    st.markdown("**Tutte**")
    filtered_chats = [
        (idx, chat)
        for idx, chat in enumerate(st.session_state.chats)
        if not filter_query
        or filter_query in chat["title"].lower()
        or any(filter_query in m.get("content", "").lower() for m in chat["messages"])
    ]
    for idx, chat in filtered_chats:
        is_current = chat["id"] == active_chat["id"]
        c_sel, c_del = st.columns([6, 1])
        with c_sel:
            label_txt = f"• {chat['title']}" if is_current else chat["title"]
            if st.button(label_txt, key=f"chat_btn_{chat['id']}", use_container_width=True):
                st.session_state.active_chat_id = chat["id"]
                st.rerun()
        with c_del:
            if st.button("×", key=f"del_chat_{chat['id']}", disabled=len(st.session_state.chats) <= 1):
                st.session_state.chats.pop(idx)
                if is_current:
                    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                st.rerun()

    with st.expander("Rinomina / Esporta / Backup"):
        new_title = st.text_input("Titolo chat", value=active_chat["title"])
        if st.button("Salva titolo", use_container_width=True) and new_title.strip():
            active_chat["title"] = new_title.strip()[:32]
            st.rerun()
        st.download_button(
            "Esporta Chat (.MD)",
            data=format_chat_markdown(active_chat["messages"], active_chat["title"]),
            file_name=f"gemini_chat_{active_chat['id']}.md",
            mime="text/markdown",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
        )
        st.download_button(
            "Backup (.JSON)",
            data=export_backup_json(),
            file_name="gemini_backup.json",
            mime="application/json",
            use_container_width=True,
        )
        backup_file = st.file_uploader("Ripristina .json", type=["json"], key="backup_loader")
        if backup_file is not None and st.button("Carica Backup", use_container_width=True):
            try:
                loaded = json.loads(backup_file.getvalue().decode("utf-8"))
                if isinstance(loaded, dict):
                    if isinstance(loaded.get("chats"), list) and loaded["chats"]:
                        valid_chats = [c for c in loaded["chats"] if isinstance(c, dict) and "id" in c and "messages" in c]
                        if valid_chats:
                            st.session_state.chats = valid_chats
                            st.session_state.active_chat_id = valid_chats[0]["id"]
                    if isinstance(loaded.get("price_items"), dict):
                        st.session_state.price_items = loaded["price_items"]
                    if isinstance(loaded.get("generated_songs"), list):
                        st.session_state.generated_songs = loaded["generated_songs"]
                st.success("Backup ripristinato.")
                st.rerun()
            except Exception as e:
                st.error(f"Backup non valido: {e}")

    with st.expander("API Keys, Modelli & Impostazioni"):
        api_key = st.text_input(
            "GEMINI API KEY",
            type="password",
            placeholder="AIzaSy...",
        )
        sb_m_idx = model_keys.index(st.session_state.selected_model_label)
        st.selectbox(
            "Modello / Provider",
            model_keys,
            index=sb_m_idx,
            key="sidebar_model_select",
            on_change=_sync_model_from_sidebar,
        )
        st.session_state.gemini_custom_model = st.text_input(
            "Gemini Model Slug (Custom)",
            value=st.session_state.gemini_custom_model,
        )
        st.session_state.openrouter_api_key = st.text_input(
            "OPENROUTER API KEY",
            type="password",
            value=st.session_state.openrouter_api_key,
        )
        st.session_state.openrouter_custom_model = st.text_input(
            "OpenRouter Slug",
            value=st.session_state.openrouter_custom_model,
        )
        st.session_state.groq_api_key = st.text_input(
            "GROQ API KEY",
            type="password",
            value=st.session_state.groq_api_key,
        )
        st.session_state.groq_custom_model = st.text_input(
            "Groq Model Slug",
            value=st.session_state.groq_custom_model,
        )
        st.session_state.live_search_enabled = st.checkbox(
            "Ricerca Live in Chat",
            value=st.session_state.live_search_enabled,
        )
        st.session_state.infinite_loop_guard = st.checkbox(
            "Auto-Rotate & Retry",
            value=st.session_state.infinite_loop_guard,
        )
        lang_keys = list(LANGUAGE_MODES.keys())
        language_choice = st.selectbox("Lingua", lang_keys, index=0)
        if language_choice == "Custom Language":
            st.session_state.custom_language_rule = st.text_input(
                "Regola lingua",
                value=st.session_state.custom_language_rule,
            )
        preset_keys = list(PRESETS.keys())
        preset_choice = st.selectbox("Modulo", preset_keys, index=0)
        base_instruction = (
            st.text_area("Direttiva modulo", value="Reply in the user's language.")
            if preset_choice == "Custom // Personalizzato"
            else PRESETS[preset_choice]
        )
        st.session_state.behavior_prompt = st.text_area(
            "Comportamento",
            value=st.session_state.behavior_prompt,
        )
        st.session_state.response_style_prompt = st.text_area(
            "Stile risposta",
            value=st.session_state.response_style_prompt,
        )
        st.session_state.anti_fuffa_mode = st.checkbox("Anti-Fuffa", value=st.session_state.anti_fuffa_mode)
        st.session_state.raw_truth_mode = st.checkbox("Raw Truth", value=st.session_state.raw_truth_mode)
        st.session_state.devils_advocate_mode = st.checkbox("Devil's Advocate", value=st.session_state.devils_advocate_mode)
        st.session_state.dual_layer_mode = st.checkbox("Engine Room (Flash + Detail)", value=st.session_state.dual_layer_mode)
        temperature = st.slider("Creatività", 0.0, 1.5, 0.3, 0.1)
        memory_turns = st.slider("Memoria (turni)", 2, 50, 12, 2)

        country_keys = list(COUNTRY_TIMEZONES.keys())
        c_idx = country_keys.index(st.session_state.origin_country) if st.session_state.origin_country in country_keys else 0
        sel_c = st.selectbox("Paese", country_keys, index=c_idx)
        if sel_c != st.session_state.origin_country:
            st.session_state.origin_country = sel_c
            if sel_c != "Altro / Custom":
                _sync_timezone_with_country()
        tz_opts = list(TIMEZONES.keys()) + ["Custom"]
        t_idx = tz_opts.index(st.session_state.timezone_choice) if st.session_state.timezone_choice in tz_opts else 0
        st.session_state.timezone_choice = st.selectbox("Timezone", tz_opts, index=t_idx)
        if st.session_state.timezone_choice == "Custom":
            st.session_state.custom_timezone = st.text_input("IANA Timezone", value=st.session_state.custom_timezone)

        if st.button("Svuota chat corrente", use_container_width=True):
            active_chat["messages"] = []
            st.rerun()

    st.divider()
    render_live_clock(_get_tz_name(), "🕒 Ora", clock_id="clock-sb-right")
    st.caption(f"📍 {st.session_state.origin_country} · {len(active_chat['messages'])} msg")

system_instruction = build_effective_system_instruction(base_instruction, language_choice)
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

if sb_tool == "Raccolta (Immagini & File)":
    st.subheader("Raccolta // Immagini AI & Esportazione File")
    ref_img_file = st.file_uploader(
        "Immagine di riferimento (opzionale per modifica)",
        type=["png", "jpg", "jpeg", "webp"],
        key="img_studio_ref_upload",
    )
    img_prompt = st.text_area(
        "Descrivi l'immagine o la modifica",
        placeholder="Es. Tramonto sul mare in stile fotorealistico...",
        height=90,
        key="raccolta_img_prompt",
    )
    ic1, ic2, ic3, ic4 = st.columns([2, 1, 1, 1])
    img_model_label = ic1.selectbox("Modello Immagini", list(IMAGE_MODELS.keys()), index=0, key="raccolta_img_model")
    img_aspect = ic2.selectbox("Formato", ["1:1", "16:9", "9:16", "4:3", "3:4"], index=0, key="raccolta_img_aspect")
    img_size = ic3.selectbox("Risoluzione", ["Auto", "1K", "2K"], index=0, key="raccolta_img_size")
    with ic4:
        st.write("")
        gen_img_clicked = st.button("Genera", use_container_width=True, key="raccolta_btn_gen")

    if gen_img_clicked:
        if not clean_key:
            st.warning("Inserisci prima la GEMINI API KEY nella sidebar a destra.")
        elif not img_prompt.strip():
            st.warning("Scrivi una descrizione per l'immagine.")
        else:
            img_anim = st.empty()
            img_anim.markdown(thinking_dots_html("Generazione immagine in corso..."), unsafe_allow_html=True)
            try:
                ref_t = (ref_img_file.getvalue(), ref_img_file.type or "image/png") if ref_img_file else None
                imgs, notes = generate_ai_image(
                    get_client(clean_key),
                    IMAGE_MODELS[img_model_label],
                    img_prompt.strip(),
                    aspect_ratio=img_aspect,
                    reference_image=ref_t,
                    image_size=img_size,
                )
                if imgs:
                    for item_img in imgs:
                        st.session_state.generated_images.insert(0, {
                            "bytes": item_img["bytes"],
                            "mime_type": item_img["mime_type"],
                            "name": item_img["name"],
                            "prompt": img_prompt.strip(),
                            "aspect": img_aspect,
                            "time": _format_italian_dt(),
                            "notes": notes,
                        })
                    st.success("Immagine generata.")
                else:
                    st.warning(notes or "Nessuna immagine restituita: prova un altro modello immagine o controlla la chiave API.")
            except Exception as e:
                st.error(f"Errore immagine: {e}")
            finally:
                img_anim.empty()

    for g_idx, g_item in enumerate(st.session_state.generated_images):
        st.image(g_item["bytes"], caption=g_item["prompt"], use_container_width=True)
        st.download_button("Scarica immagine", data=g_item["bytes"], file_name=g_item["name"], mime=g_item["mime_type"], key=f"dl_img_{g_idx}")

elif sb_tool == "Pianificato (Tracker & Research)":
    st.subheader("Deep Research & Price Tracker Universale (Qualsiasi Sito)")
    dr_topic = st.text_input("Argomento Deep Research", placeholder="Es. Stato batterie stato solido...")
    if st.button("Avvia Deep Research") and has_any_provider_key and dr_topic.strip():
        st.session_state.deep_research_result = run_deep_research(
            get_client(clean_key) if clean_key else None, active_model_id, dr_topic.strip(), system_instruction
        )
    if isinstance(st.session_state.deep_research_result, dict) and st.session_state.deep_research_result.get("report"):
        st.markdown(st.session_state.deep_research_result["report"])

    st.divider()
    st.caption("Traccia qualsiasi prodotto da qualunque sito web inserendo l'URL (o anche solo nome e prezzo).")
    with st.form("add_tracker_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2.5, 1])
        prod_name = c1.text_input("Prodotto", placeholder="Es. Monitor 27\" / Scarpe / SSD")
        prod_url = c2.text_input("URL prodotto (qualsiasi sito o ASIN)", placeholder="[https://www.esempio.it/prodotto](https://www.esempio.it/prodotto)...")
        target_p = c3.number_input("Target (€)", min_value=0.1, max_value=100000.0, value=99.0, step=1.0)

        t1, t2, t3 = st.columns([2, 1.5, 1])
        curr_p = t1.number_input("Prezzo attuale (€) (0 = prova lettura da URL)", min_value=0.0, max_value=100000.0, value=0.0, step=0.5)
        auto_fetch_url = t2.checkbox("Prova a leggere prezzo dall'URL", value=True)
        keepa_domain = t3.selectbox(
            "Keepa (se ASIN)",
            options=[("IT (8)", 8), ("COM (1)", 1), ("DE (3)", 3)],
            format_func=lambda x: x[0],
        )
        submitted_track = st.form_submit_button("Salva / Aggiorna prezzo")

    if submitted_track:
        if not prod_name.strip():
            st.warning("Inserisci il nome del prodotto.")
        else:
            key_id = prod_name.strip()
            clean_url = prod_url.strip()
            domain_name = _extract_domain(clean_url)
            asin = extract_asin(clean_url)
            keepa_link = build_keepa_url(asin, keepa_domain[1])
            final_price = float(curr_p)
            price_note = "Inserito manualmente"

            if auto_fetch_url and clean_url:
                scraped_p, scraped_note = _try_scrape_price_from_url(clean_url)
                if scraped_p is not None and final_price <= 0:
                    final_price = scraped_p
                    price_note = scraped_note
                elif scraped_p is not None and final_price > 0:
                    price_note = f"Manuale ({final_price:.2f} €) · Pagina: {scraped_p:.2f} €"
                else:
                    price_note = scraped_note

            if final_price <= 0:
                st.warning(f"Impossibile ricavare il prezzo automaticamente ({price_note}). Inserisci il prezzo attuale in €.")
            else:
                now_str = _now_local().strftime("%d/%m %H:%M")
                if key_id not in st.session_state.price_items:
                    st.session_state.price_items[key_id] = {
                        "url": clean_url,
                        "site": domain_name or "Manuale",
                        "asin": asin,
                        "keepa_url": keepa_link,
                        "target": float(target_p),
                        "note": price_note,
                        "history": [],
                    }
                else:
                    st.session_state.price_items[key_id]["target"] = float(target_p)
                    st.session_state.price_items[key_id]["note"] = price_note
                    if clean_url:
                        st.session_state.price_items[key_id]["url"] = clean_url
                        st.session_state.price_items[key_id]["site"] = domain_name or st.session_state.price_items[key_id].get("site", "Web")
                    if asin:
                        st.session_state.price_items[key_id]["asin"] = asin
                        st.session_state.price_items[key_id]["keepa_url"] = keepa_link

                st.session_state.price_items[key_id]["history"].append({"data": now_str, "prezzo": final_price})
                st.success(f"Salvato {key_id}: {final_price:.2f} € ({price_note}).")

    tracked_names = [n for n, info in st.session_state.price_items.items() if info.get("history")]
    if tracked_names:
        sel_p = st.selectbox("Seleziona prodotto salvato", tracked_names, key="sel_universal_tracker_prod")
        p_info = st.session_state.price_items[sel_p]
        hist = p_info["history"]
        prices = [h["prezzo"] for h in hist]
        latest_p = prices[-1]
        min_p = min(prices)
        max_p = max(prices)
        avg_p = sum(prices) / len(prices)
        tgt_p = p_info["target"]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("ATTUALE", f"{latest_p:.2f} €")
        m2.metric("TARGET", f"{tgt_p:.2f} €", delta=f"{latest_p - tgt_p:+.2f} €")
        m3.metric("MIN / MAX", f"{min_p:.2f} / {max_p:.2f} €")
        m4.metric("MEDIA", f"{avg_p:.2f} €")

        if p_info.get("url") and _is_safe_url(p_info["url"]):
            st.markdown(f"**Sito:** `{p_info.get('site') or 'Web'}` · [Apri pagina prodotto]({p_info['url']})")
        if p_info.get("keepa_url") and _is_safe_url(p_info["keepa_url"]):
            st.markdown(f"**Keepa:** [Apri grafico Keepa]({p_info['keepa_url']})")
        if p_info.get("note"):
            st.caption(f"Nota: {p_info['note']}")

        st.line_chart({row["data"]: row["prezzo"] for row in hist}, height=200)

        act_c1, act_c2 = st.columns(2)
        if act_c1.button("Ricontrolla ora dall'URL", use_container_width=True, key="btn_recheck_url"):
            if p_info.get("url") and _is_safe_url(p_info["url"]):
                sp, sn = _try_scrape_price_from_url(p_info["url"])
                if sp is not None:
                    p_info["history"].append({"data": _now_local().strftime("%d/%m %H:%M"), "prezzo": sp})
                    p_info["note"] = sn
                    st.success(f"Aggiornato a {sp:.2f} € ({sn}).")
                    st.rerun()
                else:
                    st.warning(f"Impossibile leggere il prezzo ora: {sn}")
            else:
                st.info("Nessun URL salvato per questo prodotto.")
        if act_c2.button("Rimuovi prodotto", use_container_width=True, key="btn_del_tracker_prod"):
            del st.session_state.price_items[sel_p]
            st.rerun()

elif sb_tool == "Personalizza (API, Modelli & Stile)":
    st.subheader("Personalizza // API, Modelli & Istruzioni")
    st.info("Usa i campi in 'API Keys, Modelli & Impostazioni' nella sidebar a destra per configurare chiavi, modelli e stile.")

elif sb_tool == "Altro (Musica, Code & Wiki)":
    st.subheader("Code Interpreter, Canvas, Musica & Wikipedia")
    py_code = st.text_area("Python Sandbox", value="import math\nchart_data = [round(math.sin(i/2)*10+12, 2) for i in range(10)]\nresult = f'Max: {max(chart_data)}'\nprint(result)", height=110)
    if st.button("Esegui Python"):
        st.session_state.sandbox_output = run_python_sandbox(py_code)
    if isinstance(st.session_state.sandbox_output, dict) and st.session_state.sandbox_output.get("ok"):
        st.code(st.session_state.sandbox_output.get("stdout", ""))
        if st.session_state.sandbox_output.get("chart_data"):
            st.line_chart(st.session_state.sandbox_output["chart_data"], height=180)

    w_q = st.text_input("Cerca su Wikipedia", placeholder="Es. Alan Turing")
    if st.button("Cerca Wiki") and w_q.strip():
        st.session_state.wiki_result = search_wikipedia(w_q.strip(), lang="it")
    if isinstance(st.session_state.wiki_result, dict) and st.session_state.wiki_result.get("ok"):
        st.markdown(f"**{st.session_state.wiki_result['title']}**: {st.session_state.wiki_result['extract']}")

else:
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
        with st.expander("Esporta ultima risposta (.DOCX / .PDF / .MD / .TXT)"):
            exp_fmt = st.selectbox("Formato", ["DOCX", "PDF", "MD", "HTML", "TXT"], index=0, key="chat_export_fmt")
            f_bytes, f_name, f_mime = build_downloadable_artifact(active_chat["title"], last_assistant_msg, exp_fmt)
            st.download_button(f"Scarica .{exp_fmt}", data=f_bytes, file_name=f_name, mime=f_mime, key="dl_last_chat_artifact")

    st.markdown('<div class="gemini-composer-shell">', unsafe_allow_html=True)
    st.markdown('<div class="gemini-composer-top-row"><span class="gemini-expand-icon" title="Espandi">⤢</span></div>', unsafe_allow_html=True)

    st.markdown('<div class="gem-composer-input">', unsafe_allow_html=True)
    typed_prompt = st.text_input(
        "Chiedi a Gemini",
        value=st.session_state.composer_draft_text,
        placeholder="Chiedi a Gemini",
        label_visibility="collapsed",
        key="main_composer_text",
    )
    st.markdown("</div>", unsafe_allow_html=True)

    c_plus, c_space, c_auto, c_mic, c_send = st.columns([0.55, 4.2, 1.35, 0.55, 0.65])
    with c_plus:
        st.markdown('<div class="gem-plus-btn">', unsafe_allow_html=True)
        if st.button("+", key="btn_plus_menu", help="Inserisci file, foto, voce o strumenti"):
            st.session_state.plus_menu_open = not st.session_state.plus_menu_open
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with c_auto:
        st.markdown('<div class="gem-auto-select">', unsafe_allow_html=True)
        bar_idx = model_keys.index(st.session_state.selected_model_label)
        st.selectbox(
            "Modello",
            model_keys,
            index=bar_idx,
            key="composer_model_select",
            label_visibility="collapsed",
            on_change=_sync_model_from_bar,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with c_mic:
        mic_clicked = st.button("🎙", key="btn_mic_toggle", help="Registra messaggio vocale")

    with c_send:
        st.markdown('<div class="gem-send-btn">', unsafe_allow_html=True)
        send_clicked = st.button("↑", key="btn_send_prompt", help="Invia")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    if mic_clicked:
        st.session_state.plus_active_tool = "voice" if st.session_state.plus_active_tool != "voice" else ""

    if st.session_state.plus_menu_open:
        st.markdown('<div class="gemini-info-box">', unsafe_allow_html=True)
        p1, p2, p3, p4 = st.columns(4)
        if p1.button("📄 Inserisci file", use_container_width=True, key="plus_opt_file"):
            st.session_state.plus_active_tool = "file"
        if p2.button("🖼️ Foto", use_container_width=True, key="plus_opt_photo"):
            st.session_state.plus_active_tool = "photo"
        if p3.button("🎙️ Voce", use_container_width=True, key="plus_opt_voice"):
            st.session_state.plus_active_tool = "voice"
        if p4.button("✨ Genera foto AI", use_container_width=True, key="plus_opt_genimg"):
            st.session_state.plus_active_tool = "genimg"
        st.markdown("</div>", unsafe_allow_html=True)

    attached_files_list = []
    if st.session_state.plus_active_tool == "file":
        up_docs = st.file_uploader(
            "Inserisci file (PDF, TXT, CSV, JSON, MD, PY)",
            type=["pdf", "txt", "csv", "json", "md", "py"],
            accept_multiple_files=True,
            key="plus_file_uploader",
        )
        if up_docs:
            attached_files_list.extend(up_docs)
    elif st.session_state.plus_active_tool == "photo":
        up_imgs = st.file_uploader(
            "Inserisci foto (PNG, JPG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="plus_photo_uploader",
        )
        if up_imgs:
            attached_files_list.extend(up_imgs)
    elif st.session_state.plus_active_tool == "voice":
        voice_data = st.audio_input("Registra audio", key=f"voice_rec_{st.session_state.voice_counter}")
        if voice_data is not None and st.button("Invia audio", key="btn_send_voice_now"):
            if not clean_key:
                st.warning("Inserisci la GEMINI API KEY nella sidebar a destra.")
            else:
                st.session_state.voice_counter += 1
                run_assistant_turn(
                    active_chat,
                    "Ascolta questo messaggio vocale e rispondi in modo chiaro.",
                    [{"kind": "audio", "name": "voice.wav", "mime_type": voice_data.type or "audio/wav", "bytes": voice_data.getvalue()}],
                    clean_key,
                    active_model_id,
                    memory_turns,
                    system_instruction,
                    temperature,
                    language_choice,
                )
    elif st.session_state.plus_active_tool == "genimg":
        gen_p = st.text_input("Descrivi la foto da generare", key="plus_genimg_prompt")
        if st.button("Crea foto", key="plus_genimg_run") and clean_key and gen_p.strip():
            try:
                imgs, notes = generate_ai_image(get_client(clean_key), "gemini-nano-banana-3", gen_p.strip())
                if imgs:
                    for item_img in imgs:
                        st.session_state.generated_images.insert(0, {
                            "bytes": item_img["bytes"],
                            "mime_type": item_img["mime_type"],
                            "name": item_img["name"],
                            "prompt": gen_p.strip(),
                            "aspect": "1:1",
                            "time": _format_italian_dt(),
                            "notes": notes,
                        })
                        st.image(item_img["bytes"], caption=gen_p.strip(), use_container_width=True)
                else:
                    st.warning(notes or "Nessuna immagine restituita dal modello.")
            except Exception as e:
                st.error(f"Errore generazione foto: {e}")

    if send_clicked:
        clean_p = (typed_prompt or "").strip()
        if not has_any_provider_key:
            st.warning("Inserisci una API Key nella sidebar a destra (in 'API Keys, Modelli & Impostazioni').")
        elif not clean_p and not attached_files_list:
            st.warning("Scrivi un messaggio o allega un file/foto tramite il pulsante +.")
        else:
            st.session_state.composer_draft_text = ""
            prep_atts = prepare_uploaded_attachments(attached_files_list)
            eff_p = clean_p or "Analizza il file o la foto allegata."
            run_assistant_turn(
                active_chat,
                eff_p,
                prep_atts,
                clean_key,
                active_model_id,
                memory_turns,
                system_instruction,
                temperature,
                language_choice,
            )