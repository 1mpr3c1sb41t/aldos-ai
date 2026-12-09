import base64
import datetime
import json
import mimetypes
import re
from pathlib import Path
import streamlit as st
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent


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
                return str(p)
    return fallback


# SOPRA (utente) = uomo | SOTTO (assistente) = ragazza
USER_AVATAR = _load_avatar_source(
    ["user-avatar.png", "user_avatar.png", "uomo.png", "man.png", "avatar-user.png"],
    "🕶️",
)
ASSISTANT_AVATAR = _load_avatar_source(
    ["gta-vi.png", "gta_vi.png", "ragazza.png", "woman.png", "assistant-avatar.png"],
    "⚡",
)
PAGE_ICON = ASSISTANT_AVATAR

st.set_page_config(
    page_title="ALDO'S AI // VICE TERMINAL",
    page_icon=PAGE_ICON,
    layout="wide",
)

GTA6_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Space+Grotesk:wght@400;600;700&family=Share+Tech+Mono&display=swap');

:root {
    --vice-night: #090714;
    --vice-panel: #130f26;
    --vice-pink: #ff2a85;
    --vice-cyan: #00e5ff;
    --vice-gold: #ffb800;
    --vice-text: #f3efff;
}

html, body, .stApp {
    overflow-x: hidden;
}

.stApp {
    background-color: var(--vice-night);
    background-image:
        linear-gradient(180deg, rgba(255, 42, 133, 0.08) 0%, rgba(9, 7, 20, 0.96) 38%),
        radial-gradient(circle at 82% 14%, rgba(255, 184, 0, 0.16), transparent 36%),
        radial-gradient(circle at 18% 78%, rgba(0, 229, 255, 0.14), transparent 42%);
    color: var(--vice-text);
    font-family: 'Space Grotesk', sans-serif;
}

.main .block-container {
    max-width: 1280px;
    padding-top: 1.35rem;
    padding-bottom: 2.5rem;
    padding-left: 1.6rem;
    padding-right: 1.6rem;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0c081b 0%, #16102e 100%);
    border-right: 2px solid rgba(255, 42, 133, 0.45);
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Anton', sans-serif;
    color: var(--vice-cyan) !important;
    letter-spacing: 1.8px;
    text-transform: uppercase;
}

.vice-header {
    border: 1px solid rgba(0, 229, 255, 0.55);
    background: linear-gradient(115deg, rgba(22, 14, 42, 0.95) 0%, rgba(58, 15, 54, 0.92) 60%, rgba(20, 32, 56, 0.95) 100%);
    padding: 1.05rem 1.35rem;
    margin-bottom: 1rem;
    border-radius: 4px;
    border-left: 5px solid var(--vice-pink);
    box-shadow: 0 10px 28px rgba(255, 42, 133, 0.14);
}

.vice-title {
    font-family: 'Anton', sans-serif;
    font-size: 2.35rem;
    font-weight: 400;
    letter-spacing: 2.5px;
    line-height: 1.05;
    margin: 0;
    text-transform: uppercase;
    background: linear-gradient(90deg, #ffffff 0%, #ff77b5 48%, #00e5ff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.vice-subtitle {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.78rem;
    color: var(--vice-gold);
    margin-top: 0.3rem;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    word-break: break-word;
}

.vice-badge {
    display: inline-block;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.72rem;
    padding: 0.2rem 0.6rem;
    margin-top: 0.55rem;
    border: 1px solid var(--vice-gold);
    color: var(--vice-gold);
    background: rgba(255, 184, 0, 0.1);
    border-radius: 3px;
    letter-spacing: 1px;
    max-width: 100%;
    word-break: break-word;
}

.vice-badge.online {
    border-color: var(--vice-cyan);
    color: var(--vice-cyan);
    background: rgba(0, 229, 255, 0.12);
}

.blackops-box {
    background: rgba(19, 15, 38, 0.92);
    border: 1px solid rgba(255, 184, 0, 0.45);
    border-left: 4px solid var(--vice-gold);
    border-radius: 4px;
    padding: 0.9rem 1.1rem;
    margin: 0.75rem 0 1rem 0;
}

.raw-truth-box {
    background: rgba(28, 10, 26, 0.94);
    border: 1px solid rgba(255, 42, 133, 0.6);
    border-left: 4px solid var(--vice-pink);
    border-radius: 4px;
    padding: 0.9rem 1.1rem;
    margin: 0.75rem 0 1rem 0;
}

div[data-testid="stChatMessage"] {
    background: rgba(19, 15, 38, 0.9);
    border: 1px solid rgba(0, 229, 255, 0.25);
    border-left: 4px solid var(--vice-cyan);
    border-radius: 4px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.75rem;
    align-items: center !important;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    border-color: rgba(255, 42, 133, 0.3);
    border-left: 4px solid var(--vice-pink);
}

/* Avatar uniforme per utente e assistente, escludendo immagini allegate (stImage) */
div[data-testid="stChatMessage"] > div:first-child,
div[data-testid="stChatMessage"] > div:first-child > div,
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"],
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] > div {
    width: 44px !important;
    height: 44px !important;
    min-width: 44px !important;
    min-height: 44px !important;
    max-width: 44px !important;
    max-height: 44px !important;
    flex: 0 0 44px !important;
    border-radius: 8px !important;
    overflow: hidden !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}

div[data-testid="stChatMessage"] img:not([data-testid="stImage"] img):not([alt]),
div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] img {
    width: 44px !important;
    height: 44px !important;
    min-width: 44px !important;
    min-height: 44px !important;
    max-width: 44px !important;
    max-height: 44px !important;
    object-fit: cover !important;
    object-position: center top !important;
    border-radius: 8px !important;
    display: block !important;
}

.stButton > button, .stDownloadButton > button {
    font-family: 'Anton', sans-serif !important;
    font-size: 0.82rem !important;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: #ffffff !important;
    background: rgba(255, 42, 133, 0.16) !important;
    border: 1px solid rgba(0, 229, 255, 0.7) !important;
    border-radius: 3px !important;
    min-height: 2.5rem;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background: linear-gradient(90deg, var(--vice-pink), var(--vice-cyan)) !important;
    color: #090714 !important;
    border-color: #ffffff !important;
}

.stButton > button:disabled, .stDownloadButton > button:disabled {
    opacity: 0.35 !important;
    border-color: #475569 !important;
    color: #94a3b8 !important;
}

div[data-testid="stChatInput"] textarea,
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    background-color: #0e0a1f !important;
    color: #ffffff !important;
    border: 1px solid rgba(0, 229, 255, 0.45) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.96rem !important;
}

div[data-testid="stChatInput"] textarea:focus,
div[data-testid="stTextInput"] input:focus {
    border-color: var(--vice-pink) !important;
    box-shadow: 0 0 12px rgba(255, 42, 133, 0.35) !important;
}

div[data-testid="stMetric"] {
    background: rgba(255, 42, 133, 0.08);
    border: 1px solid rgba(0, 229, 255, 0.28);
    padding: 0.5rem 0.7rem;
    border-radius: 4px;
}

div[data-testid="stMetricValue"] {
    font-family: 'Anton', sans-serif !important;
    color: var(--vice-gold) !important;
    font-size: 1.3rem !important;
    letter-spacing: 0.8px;
}

@media (max-width: 768px) {
    .main .block-container {
        padding-top: 0.85rem;
        padding-bottom: 2rem;
        padding-left: 0.75rem;
        padding-right: 0.75rem;
    }

    .vice-header {
        padding: 0.8rem 0.95rem;
        margin-bottom: 0.75rem;
    }

    .vice-title {
        font-size: 1.75rem;
        letter-spacing: 1.6px;
    }

    .vice-subtitle {
        font-size: 0.68rem;
        letter-spacing: 0.7px;
    }

    .vice-badge {
        font-size: 0.65rem;
        padding: 0.18rem 0.48rem;
    }

    div[data-testid="stChatMessage"] {
        padding: 0.7rem 0.78rem;
        margin-bottom: 0.6rem;
    }

    div[data-testid="stChatMessage"] > div:first-child,
    div[data-testid="stChatMessage"] > div:first-child > div,
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"],
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] > div,
    div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] img,
    div[data-testid="stChatMessage"] img:not([data-testid="stImage"] img):not([alt]) {
        width: 38px !important;
        height: 38px !important;
        min-width: 38px !important;
        min-height: 38px !important;
        max-width: 38px !important;
        max-height: 38px !important;
        flex: 0 0 38px !important;
        border-radius: 7px !important;
    }

    .stButton > button, .stDownloadButton > button {
        font-size: 0.76rem !important;
        padding-left: 0.45rem !important;
        padding-right: 0.45rem !important;
        min-height: 2.75rem;
    }

    div[data-testid="stMetricValue"] {
        font-size: 1.08rem !important;
    }
}
</style>
"""

st.markdown(GTA6_CSS, unsafe_allow_html=True)

AI_MODELS = {
    "Free // Gemini 3.5 Flash-Lite (Leggero)": "gemini-3.5-flash-lite",
    "Free // Gemini 3.8 Flash (Bilanciato)": "gemini-3.8-flash",
    "Free // Gemini 4 Hydrogen (Veloce)": "gemini-4-hydrogen",
}

PRESETS = {
    "Netrunner // Generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
    "STEM-Tutor // Matematica & Fisica": (
        "Sei un tutor rigoroso ed esperto di matematica e fisica in italiano. "
        "Risolvi i problemi passo dopo passo mostrando sempre: 1) Dati e incognite con unità del SI, "
        "2) Leggi/formule applicate in LaTeX ($...$ e $$...$$), 3) Calcoli intermedi chiari, "
        "4) Risultato finale con unità di misura e controllo di coerenza/ordine di grandezza. "
        "Se manca un dato o l'immagine è ambigua, indica chiaramente le ipotesi assunte."
    ),
    "Study-Coach // Tutte le Materie": (
        "Sei un tutor scolastico completo per tutte le materie (matematica, fisica, italiano, storia, "
        "filosofia, scienze, lingue, diritto ed economia) in italiano. Spiega in modo chiaro, ordinato "
        "e adatto al livello richiesto, con schemi riassuntivi e domande chiave per ripassare."
    ),
    "Match-Analyst // Calcio & Quote": (
        "Sei un analista calcistico pragmatico in italiano. Valuta forma, assenze, ritmo, "
        "esito 1X2/doppia chance e mercati gol/over-under con chiarezza e senza garanzie assolute."
    ),
    "Prompt-Forge // Generatore Prompt": (
        "Trasforma l'idea dell'utente in un prompt strutturato, preciso e pronto all'uso in italiano, "
        "specificando ruolo, contesto, vincoli e formato di output."
    ),
    "Code-Hacker // Programmazione": (
        "Sei un programmatore esperto. Fornisci codice pulito, commentato e spiegazioni essenziali in italiano."
    ),
    "Optic-Scanner // Foto & PDF": (
        "Analizza immagini e documenti in modo ordinato e accurato in italiano, evidenziando dettagli chiave."
    ),
    "Custom // Personalizzato": "",
}

DEFAULT_QUICK_ACTIONS = {
    "3 Punti": "Riassumi in 3 punti elenco chiari l'ultimo argomento o file inviato.",
    "Semplice": "Spiega l'ultimo argomento in modo semplice con un esempio pratico.",
    "Bug / Fix": "Analizza l'ultimo codice o testo inviato, trova eventuali problemi e miglioralo.",
    "EN <-> IT": "Traduci l'ultimo messaggio o documento (dall'inglese all'italiano o viceversa).",
}

QUICK_ACTIONS_BY_PRESET = {
    "Netrunner // Generale": DEFAULT_QUICK_ACTIONS,
    "STEM-Tutor // Matematica & Fisica": {
        "Passaggi & Formula": (
            "Risolvi o spiega l'ultimo problema/argomento mostrando formule in LaTeX, "
            "tutti i passaggi intermedi e il risultato finale verificato."
        ),
        "Esercizio Simile": (
            "Crea un esercizio simile a quello appena trattato (di difficoltà equivalente) con soluzione "
            "passo passo in fondo."
        ),
        "Schema / Mappa": (
            "Crea uno schema riassuntivo chiaro e ordinato dei concetti e delle formule chiave "
            "dell'ultimo argomento o file."
        ),
        "Controlla Errori": (
            "Controlla l'ultimo svolgimento, testo o foto inviata: individua eventuali errori di calcolo, "
            "concetto o unità di misura e mostra la correzione."
        ),
    },
    "Study-Coach // Tutte le Materie": {
        "Riassunto Chiave": "Fai un riassunto ordinato e chiaro dei punti essenziali dell'ultimo argomento o file.",
        "Domande Orale": "Fammi 4 domande d'interrogazione/verifica sull'ultimo argomento, poi dammi i punti chiave delle risposte.",
        "Schema / Mappa": "Crea uno schema riassuntivo con concetti, date/nomi/formule chiave e collegamenti.",
        "Semplice": "Spiega l'ultimo argomento con parole semplici e un esempio concreto.",
    },
    "Match-Analyst // Calcio & Quote": {
        "Lettura Match": "Analizza l'ultimo match o scenario indicato evidenziando forma, ritmo e fattori chiave.",
        "Mercati Gol": "Valuta in modo ragionato i mercati gol (Over/Under, Gol/NoGol) e le possibili variabili.",
        "Punti Chiave": "Elenca i 4 fattori principali che possono indirizzare l'esito dell'incontro.",
        "Sintesi Flash": "Dammi una sintesi rapida e diretta in poche righe.",
    },
    "Prompt-Forge // Generatore Prompt": {
        "Prompt Pro": "Trasforma l'ultima richiesta in un prompt strutturato, chiaro e ad alta efficacia.",
        "Variante Breve": "Crea una versione compatta e diretta del prompt.",
        "Aggiungi Vincoli": "Arricchisci il prompt con vincoli, criteri di qualità e casi limite.",
        "Formato JSON": "Riscrivi il prompt chiedendo un output strutturato in formato JSON.",
    },
    "Code-Hacker // Programmazione": {
        "Trova Bug": "Trova eventuali bug, errori logici o edge case nell'ultimo codice e mostrami la correzione.",
        "Ottimizza": "Ottimizza l'ultimo codice per leggibilità, pulizia e prestazioni.",
        "Commenta Codice": "Restituisci l'ultimo codice con commenti essenziali e chiari.",
        "Test / Esempio": "Mostra un esempio pratico di utilizzo o casi di test per l'ultimo codice.",
    },
    "Optic-Scanner // Foto & PDF": {
        "Estrai Dati": "Estrai e organizza in modo pulito i dati, testi o numeri principali dall'ultimo allegato.",
        "Riassunto": "Riassumi in modo chiaro e sintetico l'ultimo documento o immagine inviata.",
        "Punti Critici": "Segnala eventuali ambiguità, parti illeggibili o dettagli importanti nell'allegato.",
        "Spiega Allegato": "Spiega in modo semplice e ordinato ciò che mostra l'ultimo allegato.",
    },
    "Custom // Personalizzato": DEFAULT_QUICK_ACTIONS,
}

IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp"}
TEXT_EXTS = (".txt", ".csv", ".json", ".md", ".py", ".log", ".xml", ".html")


def make_chat(title: str = "Nuova Sessione") -> dict:
    return {
        "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "title": title,
        "messages": [],
    }


if "chats" not in st.session_state or not st.session_state.chats:
    first = make_chat("Sessione #01")
    st.session_state.chats = [first]
    st.session_state.active_chat_id = first["id"]

if "active_key" not in st.session_state:
    st.session_state.active_key = ""

if "price_items" not in st.session_state:
    st.session_state.price_items = {}

if "voice_counter" not in st.session_state:
    st.session_state.voice_counter = 0

if "last_call_time" not in st.session_state:
    st.session_state.last_call_time = None

if "behavior_prompt" not in st.session_state:
    st.session_state.behavior_prompt = ""

if "response_style_prompt" not in st.session_state:
    st.session_state.response_style_prompt = ""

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


def get_active_chat() -> dict:
    for c in st.session_state.chats:
        if c["id"] == st.session_state.active_chat_id:
            return c
    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
    return st.session_state.chats[0]


def update_chat_title_if_needed(chat: dict, prompt_text: str) -> None:
    if chat["title"].startswith("Sessione #") and prompt_text.strip():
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
    return f"https://keepa.com/#!product/{domain_id}-{asin}" if asin else ""


@st.cache_resource
def get_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


def build_effective_system_instruction(base_instruction: str) -> str:
    parts: list[str] = []
    if base_instruction.strip():
        parts.append(base_instruction.strip())

    if st.session_state.behavior_prompt.strip():
        parts.append(f"Comportamento con l'utente: {st.session_state.behavior_prompt.strip()}")

    if st.session_state.response_style_prompt.strip():
        parts.append(f"Stile di risposta richiesto: {st.session_state.response_style_prompt.strip()}")

    if st.session_state.anti_fuffa_mode:
        parts.append(
            "PROTOCOLLO ANTI-FUFFA: zero frasi di riempimento, zero preamboli inutili e zero scuse generiche. "
            "Se manca un dato fondamentale per rispondere in modo affidabile, segnalalo in una riga "
            "senza inventare cifre o fatti."
        )

    if st.session_state.raw_truth_mode:
        parts.append(
            "PROTOCOLLO CRUDA VERITÀ: di' solo la verità nuda e cruda, senza addolcire, senza complimenti "
            "di facciata e senza giri di parole. Evidenzia subito cosa non torna, dove ci sono illusioni, "
            "errori o rischi concreti e qual è la realtà dei fatti."
        )

    if st.session_state.devils_advocate_mode:
        parts.append(
            "PROTOCOLLO AVVOCATO DEL DIAVOLO: oltre alla risposta principale, aggiungi una breve sezione "
            "'Contro-ipotesi & Punti critici' che mette alla prova assunzioni, rischi o casi limite."
        )

    if st.session_state.dual_layer_mode:
        parts.append(
            "PROTOCOLLO SALA MACCHINE (DOPPIO LIVELLO): struttura la risposta in due blocchi netti: "
            "1) 'FLASH (3 RIGHE)' per l'essenziale immediato, 2) 'DETTAGLIO OPERATIVO' per analisi, "
            "passaggi, esempi o codice."
        )

    return "\n".join(parts)


def build_contents(messages: list[dict], limit: int) -> list[types.Content]:
    recent = messages[-limit:]
    contents: list[types.Content] = []
    for m in recent:
        role = "user" if m["role"] == "user" else "model"
        parts: list[types.Part] = []
        if m.get("content"):
            parts.append(types.Part.from_text(text=m["content"]))
        for att in m.get("attachments", []):
            if att["kind"] == "text_doc":
                parts.append(
                    types.Part.from_text(
                        text=f"\n--- FILE: {att['name']} ---\n{att['text']}\n--- FINE FILE ---"
                    )
                )
            else:
                parts.append(
                    types.Part.from_bytes(
                        data=att["bytes"],
                        mime_type=att["mime_type"],
                    )
                )
        if parts:
            contents.append(types.Content(role=role, parts=parts))
    return contents


def generate_stream(
    client: genai.Client,
    model_id: str,
    contents: list[types.Content],
    system_instruction: str,
    temperature: float,
):
    response_stream = client.models.generate_content_stream(
        model=model_id,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
        ),
    )
    for chunk in response_stream:
        if chunk.text:
            yield chunk.text


def format_chat_markdown(messages: list[dict], title: str) -> str:
    lines = [f"# LOG // {title}\n"]
    for m in messages:
        autore = "USER" if m["role"] == "user" else "ALDO'S AI"
        lines.append(f"### [{autore}]")
        if m.get("attachments"):
            nomi = ", ".join(att.get("name", "file") for att in m["attachments"])
            lines.append(f"*Allegati: {nomi}*")
        lines.append(m.get("content", "") + "\n")
    return "\n".join(lines)


def export_backup_json() -> str:
    payload = {
        "exported_at": datetime.datetime.now().isoformat(),
        "chats": st.session_state.chats,
        "price_items": st.session_state.price_items,
        "behavior_prompt": st.session_state.behavior_prompt,
        "response_style_prompt": st.session_state.response_style_prompt,
        "blackops": {
            "anti_fuffa_mode": st.session_state.anti_fuffa_mode,
            "raw_truth_mode": st.session_state.raw_truth_mode,
            "devils_advocate_mode": st.session_state.devils_advocate_mode,
            "dual_layer_mode": st.session_state.dual_layer_mode,
            "session_dossier": st.session_state.session_dossier,
            "what_if_output": st.session_state.what_if_output,
            "raw_truth_output": st.session_state.raw_truth_output,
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
) -> None:
    update_chat_title_if_needed(chat, user_text)
    chat["messages"].append({"role": "user", "content": user_text, "attachments": attachments})

    with st.chat_message("user", avatar=USER_AVATAR):
        for att in attachments:
            if att["kind"] == "image":
                st.image(att["bytes"], caption=att["name"], use_container_width=True)
            elif att["kind"] == "audio":
                st.audio(att["bytes"], format=att["mime_type"])
            else:
                st.caption(f"📎 {att['name']}")
        st.markdown(user_text)

    client = get_client(clean_key)
    contents = build_contents(chat["messages"], memory_turns)
    st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        try:
            reply = st.write_stream(
                generate_stream(client, model_id, contents, system_instruction, temperature)
            )
            if not reply:
                reply = "Nessun segnale testuale ricevuto dal nodo."
                st.markdown(reply)
            chat["messages"].append({"role": "assistant", "content": reply})
            st.rerun()
        except Exception as e:
            error_text = str(e)
            if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                st.error(
                    "LIMIT QUOTA [429]: troppe richieste in poco tempo sulla chiave in uso. "
                    "Attendi circa 60 secondi e riprova."
                )
            elif "403" in error_text or "404" in error_text or "PERMISSION_DENIED" in error_text:
                st.error(
                    f"MODELLO NON ABILITATO O CHIAVE SENZA ACCESSO: {error_text}\n\n"
                    "Prova a selezionare un altro modello Free nella sidebar."
                )
            else:
                st.error(f"SYSTEM ERROR: {error_text}")


active_chat = get_active_chat()

with st.sidebar:
    st.header("CHAT HISTORY")
    filter_query = st.text_input(
        "FILTRO SESSIONI / PRODOTTI",
        placeholder="Filtra chat o prodotti...",
        help="Filtra l'elenco delle chat salvate e dei prodotti nel Price Tracker.",
    ).strip().lower()

    if st.button("+ NUOVA CHAT", use_container_width=True):
        new_c = make_chat(f"Sessione #{len(st.session_state.chats) + 1:02d}")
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
        st.caption("Nessuna chat corrisponde al filtro.")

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
                help="Elimina chat",
            ):
                st.session_state.chats.pop(idx)
                if is_current:
                    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                st.rerun()

    with st.expander("Rinomina chat"):
        new_title = st.text_input("Nome sessione", value=active_chat["title"])
        if st.button("SALVA", use_container_width=True) and new_title.strip():
            active_chat["title"] = new_title.strip()[:32]
            st.rerun()

    st.divider()
    st.header("SYS // ACCESS")
    api_key = st.text_input(
        "GEMINI API KEY",
        type="password",
        placeholder="AIzaSy...",
        help="Chiave gratuita da aistudio.google.com; resta solo nella sessione browser.",
    )

    model_keys = list(AI_MODELS.keys())
    model_label = st.selectbox("LIVELLO AI (FREE)", model_keys, index=0)
    active_model_id = AI_MODELS[model_label]

    preset_keys = list(PRESETS.keys())
    preset_choice = st.selectbox("MODULO", preset_keys, index=0)

    if preset_choice == "Custom // Personalizzato":
        base_instruction = st.text_area(
            "Direttiva del modulo",
            value="Rispondi in modo chiaro, pratico e sintetico in italiano.",
        )
    else:
        base_instruction = PRESETS[preset_choice]

    st.divider()
    st.header("INTERAZIONE & STILE")

    st.session_state.behavior_prompt = st.text_area(
        "COME SI COMPORTA CON TE",
        value=st.session_state.behavior_prompt,
        placeholder="Scrivi tu come deve comportarsi con te (es. vai subito al punto, fai una domanda solo se serve, proponi alternative...)",
    )

    st.session_state.response_style_prompt = st.text_area(
        "COME TI RISPONDE",
        value=st.session_state.response_style_prompt,
        placeholder="Scrivi tu il tuo stile di risposta (es. punti brevi, tono diretto, schemi chiari, niente giri di parole...)",
    )

    st.divider()
    st.header("BLACK OPS // EXTRA AI")
    st.session_state.anti_fuffa_mode = st.checkbox(
        "ANTI-FUFFA (Zero riempitivi)",
        value=st.session_state.anti_fuffa_mode,
        help="Blocca frasi di contorno e vieta invenzioni quando manca un dato.",
    )
    st.session_state.raw_truth_mode = st.checkbox(
        "CRUDA VERITÀ (Senza sconti)",
        value=st.session_state.raw_truth_mode,
        help="Dice solo la verità nuda e cruda, senza addolcire o compiacere.",
    )
    st.session_state.devils_advocate_mode = st.checkbox(
        "AVVOCATO DEL DIAVOLO (Stress-test)",
        value=st.session_state.devils_advocate_mode,
        help="Aggiunge sempre una sezione su rischi, falle logiche o casi limite.",
    )
    st.session_state.dual_layer_mode = st.checkbox(
        "SALA MACCHINE (Flash + Dettaglio)",
        value=st.session_state.dual_layer_mode,
        help="Divide ogni risposta in sintesi rapida in 3 righe e approfondimento operativo.",
    )

    system_instruction = build_effective_system_instruction(base_instruction)

    temperature = st.slider("CREATIVITÀ", min_value=0.0, max_value=1.5, value=0.3, step=0.1)
    memory_turns = st.slider("MEMORIA (TURNI)", min_value=2, max_value=12, value=6, step=2)

    st.divider()
    total_chars = sum(len(m.get("content", "")) for m in active_chat["messages"])
    m1, m2 = st.columns(2)
    m1.metric("MESSAGGI", len(active_chat["messages"]))
    m2.metric("TOKEN ~", total_chars // 4)
    if st.session_state.last_call_time:
        st.caption(f"Ultimo invio: `{st.session_state.last_call_time}`")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("WIPE", use_container_width=True):
            active_chat["messages"] = []
            st.session_state.session_dossier = ""
            st.session_state.what_if_output = ""
            st.session_state.raw_truth_output = ""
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
        file_name=f"aldos_ai_{active_chat['id']}.md",
        mime="text/markdown",
        disabled=not bool(active_chat["messages"]),
        use_container_width=True,
    )

    with st.expander("Backup & Ripristino JSON"):
        st.download_button(
            "SCARICA BACKUP (.JSON)",
            data=export_backup_json(),
            file_name="aldos_ai_backup.json",
            mime="application/json",
            use_container_width=True,
        )
        backup_file = st.file_uploader("Ripristina file .json", type=["json"], key="backup_loader")
        if backup_file is not None and st.button("CARICA BACKUP", use_container_width=True):
            try:
                loaded = json.loads(backup_file.getvalue().decode("utf-8"))
                if isinstance(loaded.get("chats"), list) and loaded["chats"]:
                    st.session_state.chats = loaded["chats"]
                    st.session_state.active_chat_id = loaded["chats"][0]["id"]
                if isinstance(loaded.get("price_items"), dict):
                    st.session_state.price_items = loaded["price_items"]
                if isinstance(loaded.get("behavior_prompt"), str):
                    st.session_state.behavior_prompt = loaded["behavior_prompt"]
                if isinstance(loaded.get("response_style_prompt"), str):
                    st.session_state.response_style_prompt = loaded["response_style_prompt"]
                bo = loaded.get("blackops") if isinstance(loaded.get("blackops"), dict) else {}
                if isinstance(bo.get("anti_fuffa_mode"), bool):
                    st.session_state.anti_fuffa_mode = bo["anti_fuffa_mode"]
                if isinstance(bo.get("raw_truth_mode"), bool):
                    st.session_state.raw_truth_mode = bo["raw_truth_mode"]
                if isinstance(bo.get("devils_advocate_mode"), bool):
                    st.session_state.devils_advocate_mode = bo["devils_advocate_mode"]
                if isinstance(bo.get("dual_layer_mode"), bool):
                    st.session_state.dual_layer_mode = bo["dual_layer_mode"]
                if isinstance(bo.get("session_dossier"), str):
                    st.session_state.session_dossier = bo["session_dossier"]
                if isinstance(bo.get("what_if_output"), str):
                    st.session_state.what_if_output = bo["what_if_output"]
                if isinstance(bo.get("raw_truth_output"), str):
                    st.session_state.raw_truth_output = bo["raw_truth_output"]
                st.success("Backup ripristinato.")
                st.rerun()
            except Exception as e:
                st.error(f"Backup non valido: {e}")

clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

status_html = (
    f'<span class="vice-badge online">● VICE LINK ONLINE // {active_model_id.upper()}</span>'
    if clean_key
    else '<span class="vice-badge">▲ STANDBY // INSERISCI GEMINI API KEY</span>'
)

st.markdown(
    f"""
    <div class="vice-header">
        <div class="vice-title">ALDO'S AI</div>
        <div class="vice-subtitle">LEONIDA NIGHT TERMINAL // FREE TIER & ZERO-COST CLIENT KEY</div>
        {status_html}
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_tracker = st.tabs(["NEURAL CHAT", "PRICE TRACKER // KEEPA"])

with tab_chat:
    b_col1, b_col2, b_col3, b_col4 = st.columns(4)
    with b_col1:
        raw_truth_clicked = st.button(
            "CRUDA VERITÀ",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Dice solo la verità nuda e cruda sull'ultimo argomento senza addolcire.",
        )
    with b_col2:
        dossier_clicked = st.button(
            "DOSSIER SESSIONE",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Estrae decisioni, numeri chiave, nodi aperti e prossimo passo dalla chat.",
        )
    with b_col3:
        what_if_clicked = st.button(
            "WHAT-IF LAB (3 SCENARI)",
            disabled=not bool(active_chat["messages"]),
            use_container_width=True,
            help="Simula scenario ottimale, base e peggiore sull'ultimo argomento della chat.",
        )
    with b_col4:
        clear_extra_clicked = st.button(
            "PULISCI BOX EXTRA",
            disabled=not bool(
                st.session_state.session_dossier
                or st.session_state.what_if_output
                or st.session_state.raw_truth_output
            ),
            use_container_width=True,
        )

    if clear_extra_clicked:
        st.session_state.session_dossier = ""
        st.session_state.what_if_output = ""
        st.session_state.raw_truth_output = ""
        st.rerun()

    if raw_truth_clicked:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        else:
            client = get_client(clean_key)
            st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
            raw_truth_prompt = (
                "Di' solo la cruda verità, senza filtri, senza sconti e senza compiacere, su ciò che è emerso "
                "nell'ultimo argomento/messaggio/file della chat. Indica in modo secco: "
                "1) Cosa è vero / reale senza illusioni, "
                "2) Cosa non sta in piedi o è rischioso/sbagliato, "
                "3) Cosa va fatto davvero."
            )
            try:
                truth_contents = build_contents(active_chat["messages"], min(len(active_chat["messages"]), 8))
                truth_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=raw_truth_prompt)])
                )
                st.session_state.raw_truth_output = "".join(
                    generate_stream(client, active_model_id, truth_contents, system_instruction, 0.25)
                ) or "Nessuna risposta."
                st.rerun()
            except Exception as e:
                st.error(f"Errore Cruda Verità: {e}")

    if dossier_clicked:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        else:
            client = get_client(clean_key)
            st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
            dossier_prompt = (
                "Analizza tutta la conversazione corrente e genera un DOSSIER operativo in italiano con esattamente "
                "queste 4 voci sintetiche:\n"
                "- **Decisioni / Punti fermi:**\n"
                "- **Numeri / Dati / Parametri chiave:**\n"
                "- **Nodi aperti / Dubbi:**\n"
                "- **Prossimo passo immediato:**"
            )
            try:
                dossier_contents = build_contents(active_chat["messages"], len(active_chat["messages"]))
                dossier_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=dossier_prompt)])
                )
                st.session_state.session_dossier = "".join(
                    generate_stream(client, active_model_id, dossier_contents, system_instruction, 0.2)
                ) or "Nessun dato estraibile."
                st.rerun()
            except Exception as e:
                st.error(f"Errore Dossier: {e}")

    if what_if_clicked:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        else:
            client = get_client(clean_key)
            st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
            what_if_prompt = (
                "Prendi l'ultimo argomento o decisione della chat e costruisci una tabella sintetica in italiano "
                "con 3 righe di scenario: **Ottimale**, **Base**, **Rischio / Peggiore**, indicando "
                "per ciascuno *Innesco*, *Effetto* e *Contromossa pratica*."
            )
            try:
                lab_contents = build_contents(active_chat["messages"], min(len(active_chat["messages"]), 8))
                lab_contents.append(
                    types.Content(role="user", parts=[types.Part.from_text(text=what_if_prompt)])
                )
                st.session_state.what_if_output = "".join(
                    generate_stream(client, active_model_id, lab_contents, system_instruction, 0.4)
                ) or "Nessuno scenario generato."
                st.rerun()
            except Exception as e:
                st.error(f"Errore What-If Lab: {e}")

    if st.session_state.raw_truth_output:
        st.markdown(
            f"""
            <div class="raw-truth-box">
                <div class="vice-subtitle" style="margin-top:0; color:#ff77b5;">CRUDA VERITÀ // SENZA FILTRI</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.raw_truth_output)

    if st.session_state.session_dossier:
        st.markdown(
            f"""
            <div class="blackops-box">
                <div class="vice-subtitle" style="margin-top:0;">DOSSIER OPERATIVO // SESSIONE</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.session_dossier)

    if st.session_state.what_if_output:
        st.markdown(
            f"""
            <div class="blackops-box">
                <div class="vice-subtitle" style="margin-top:0;">WHAT-IF LAB // 3 SCENARI</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(st.session_state.what_if_output)

    for msg in active_chat["messages"]:
        avatar = ASSISTANT_AVATAR if msg["role"] == "assistant" else USER_AVATAR
        with st.chat_message(msg["role"], avatar=avatar):
            for att in msg.get("attachments", []):
                if att["kind"] == "image":
                    st.image(att["bytes"], caption=att["name"], use_container_width=True)
                elif att["kind"] == "audio":
                    st.audio(att["bytes"], format=att["mime_type"])
                else:
                    st.caption(f"📎 {att['name']}")
            if msg.get("content"):
                st.markdown(msg["content"])

    if regenerate_clicked:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        else:
            active_chat["messages"].pop()
            client = get_client(clean_key)
            contents = build_contents(active_chat["messages"], memory_turns)
            st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
            with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
                try:
                    reply = st.write_stream(
                        generate_stream(client, active_model_id, contents, system_instruction, temperature)
                    )
                    if not reply:
                        reply = "Nessun segnale testuale ricevuto dal nodo."
                        st.markdown(reply)
                    active_chat["messages"].append({"role": "assistant", "content": reply})
                    st.rerun()
                except Exception as e:
                    st.error(f"SYSTEM ERROR: {e}")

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

    if triggered_quick_prompt:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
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
            )

    with st.expander("Input Vocale"):
        voice_data = st.audio_input("Registra messaggio vocale", key=f"voice_rec_{st.session_state.voice_counter}")
        if voice_data is not None and st.button("INVIA VOCALE", use_container_width=True):
            if not clean_key:
                st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
            else:
                audio_att = [{
                    "kind": "audio",
                    "name": "messaggio_vocale.wav",
                    "mime_type": voice_data.type or "audio/wav",
                    "bytes": voice_data.getvalue(),
                }]
                st.session_state.voice_counter += 1
                run_assistant_turn(
                    active_chat,
                    "Ascolta questo messaggio vocale e rispondi in italiano in modo chiaro e utile.",
                    audio_att,
                    clean_key,
                    active_model_id,
                    memory_turns,
                    system_instruction,
                    temperature,
                )

    submission = st.chat_input(
        "Scrivi un messaggio, un problema, una domanda o allega foto, PDF o file...",
        accept_file="multiple",
        file_type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "json", "md", "py"],
    )

    if submission is not None:
        prompt_text = (submission.text or "").strip()
        attached_files = list(submission.files or [])

        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        elif not prompt_text and not attached_files:
            st.warning("Scrivi un messaggio oppure allega almeno un file.")
        else:
            prepared_atts = prepare_uploaded_attachments(attached_files)
            effective_prompt = prompt_text or "Analizza e risolvi in dettaglio ciò che è presente nei file allegati."
            run_assistant_turn(
                active_chat,
                effective_prompt,
                prepared_atts,
                clean_key,
                active_model_id,
                memory_turns,
                system_instruction,
                temperature,
            )

with tab_tracker:
    st.subheader("Price Tracker // ASIN & Keepa Hub")
    st.caption(
        "Inserisci nome, prezzo attuale, target e (opzionale) link/ASIN Amazon per generare il link Keepa "
        "e monitorare lo storico."
    )

    with st.form("add_tracker_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        prod_name = c1.text_input("Prodotto", placeholder="Es. SSD NVMe 1TB")
        prod_link_or_asin = c2.text_input(
            "Link Amazon o ASIN (opzionale)",
            placeholder="https://www.amazon.it/dp/B0... oppure B0...",
        )
        target_price = c3.number_input("Target (€)", min_value=0.5, max_value=20000.0, value=99.0, step=1.0)

        t_col1, t_col2 = st.columns([2, 1])
        current_price = t_col1.number_input("Prezzo attuale (€)", min_value=0.0, max_value=20000.0, value=0.0, step=0.5)
        keepa_domain = t_col2.selectbox(
            "Store Keepa",
            options=[("Amazon.it (8)", 8), ("Amazon.com (1)", 1), ("Amazon.de (3)", 3)],
            format_func=lambda x: x[0],
        )
        submitted_track = st.form_submit_button("SALVA / AGGIORNA PREZZO")

    if submitted_track:
        if not prod_name.strip():
            st.warning("Inserisci il nome del prodotto.")
        elif current_price <= 0:
            st.warning("Inserisci un prezzo attuale maggiore di 0 €.")
        else:
            key_id = prod_name.strip()
            now_str = datetime.datetime.now().strftime("%d/%m %H:%M")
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
            st.success(f"Registrato {key_id}: {current_price:.2f} €.")

    all_prod_names = list(st.session_state.price_items.keys())
    only_hit_target = st.checkbox("Solo target raggiunti", value=False)

    visible_prod_names = []
    for p in all_prod_names:
        if filter_query and filter_query not in p.lower():
            continue
        p_info = st.session_state.price_items[p]
        p_latest = p_info["history"][-1]["prezzo"]
        if only_hit_target and p_latest > p_info["target"]:
            continue
        visible_prod_names.append(p)

    if not all_prod_names:
        st.info("Nessun prodotto monitorato.")
    elif not visible_prod_names:
        st.info("Nessun prodotto corrisponde ai filtri attivi.")
    else:
        selected_prod = st.selectbox("Seleziona prodotto", visible_prod_names)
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
        k1.metric("ATTUALE", f"{latest_price:.2f} €")
        k2.metric("TARGET", f"{target:.2f} €", delta=f"{diff_target:+.2f} €")
        k3.metric("MIN / MAX", f"{min_price:.0f} / {max_price:.0f} €")
        k4.metric("VS MEDIA", f"{pct_vs_avg:+.1f}%")

        if latest_price <= target:
            st.success(f"Target raggiunto ({latest_price:.2f} € <= {target:.2f} €).")
        else:
            st.info(f"Sopra il target di {diff_target:.2f} € (media registrata: {avg_price:.2f} €).")

        info_cols = st.columns(2)
        if item.get("asin"):
            info_cols[0].markdown(f"**ASIN:** `{item['asin']}`")
        if item.get("keepa_url"):
            info_cols[1].markdown(f"**Keepa:** [Apri grafico Keepa]({item['keepa_url']})")
        elif item.get("url"):
            info_cols[0].markdown(f"**Link/Rif:** `{item['url']}`")

        st.line_chart({row["data"]: row["prezzo"] for row in hist}, height=215)

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("ANALIZZA CON AI", use_container_width=True):
                if not clean_key:
                    st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
                else:
                    advice_prompt = (
                        f"Analizza in italiano il prodotto '{selected_prod}' (ASIN: {item.get('asin') or 'n/d'}): "
                        f"prezzo attuale {latest_price:.2f} €, target {target:.2f} €, "
                        f"min {min_price:.2f} €, max {max_price:.2f} €, media {avg_price:.2f} €, "
                        f"storico {hist}. Conviene comprare ora o aspettare?"
                    )
                    update_chat_title_if_needed(active_chat, f"Tracker: {selected_prod}")
                    active_chat["messages"].append({"role": "user", "content": advice_prompt})
                    client = get_client(clean_key)
                    st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
                    try:
                        reply = "".join(
                            generate_stream(
                                client,
                                active_model_id,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                            )
                        ) or "Nessuna risposta."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Analisi aggiunta nella scheda NEURAL CHAT.")
                    except Exception as e:
                        st.error(f"Errore: {e}")
        with col_b:
            if st.button("RIMUOVI", use_container_width=True):
                del st.session_state.price_items[selected_prod]
                st.rerun()

        if len(all_prod_names) >= 2:
            st.divider()
            cmp1, cmp2 = st.columns(2)
            p_a = cmp1.selectbox("Prodotto A", all_prod_names, index=0, key="cmp_a")
            p_b = cmp2.selectbox("Prodotto B", all_prod_names, index=1, key="cmp_b")
            if st.button("CONFRONTA A vs B", use_container_width=True):
                if not clean_key:
                    st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
                elif p_a == p_b:
                    st.warning("Seleziona due prodotti diversi.")
                else:
                    info_a = st.session_state.price_items[p_a]
                    info_b = st.session_state.price_items[p_b]
                    cmp_prompt = (
                        f"Confronta in italiano con una tabella sintetica (pro, contro, qualità/prezzo):\n"
                        f"- {p_a}: attuale {info_a['history'][-1]['prezzo']:.2f} €, target {info_a['target']:.2f} €\n"
                        f"- {p_b}: attuale {info_b['history'][-1]['prezzo']:.2f} €, target {info_b['target']:.2f} €"
                    )
                    update_chat_title_if_needed(active_chat, f"VS: {p_a} / {p_b}")
                    active_chat["messages"].append({"role": "user", "content": cmp_prompt})
                    client = get_client(clean_key)
                    st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
                    try:
                        reply = "".join(
                            generate_stream(
                                client,
                                active_model_id,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                            )
                        ) or "Nessuna risposta."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Confronto aggiunto nella scheda NEURAL CHAT.")
                    except Exception as e:
                        st.error(f"Errore: {e}")