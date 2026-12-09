import datetime
import json
import re
import urllib.request
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="ALDO'S AI // CYBER TERMINAL",
    page_icon="⚡",
    layout="wide",
)

CYBERPUNK_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Share+Tech+Mono&family=Rajdhani:wght@400;600;700&display=swap');

:root {
    --bg-dark: #07080f;
    --bg-panel: #0d1021;
    --neon-cyan: #00f3ff;
    --neon-pink: #ff007f;
    --neon-yellow: #fcee0a;
    --text-main: #e2e8f0;
}

.stApp {
    background-color: var(--bg-dark);
    background-image:
        linear-gradient(rgba(0, 243, 255, 0.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 243, 255, 0.035) 1px, transparent 1px),
        radial-gradient(circle at 15% 15%, rgba(255, 0, 127, 0.12), transparent 40%),
        radial-gradient(circle at 85% 80%, rgba(0, 243, 255, 0.12), transparent 40%);
    background-size: 36px 36px, 36px 36px, 100% 100%, 100% 100%;
    color: var(--text-main);
    font-family: 'Rajdhani', sans-serif;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090b16 0%, #0e1226 100%);
    border-right: 1px solid rgba(0, 243, 255, 0.32);
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-family: 'Orbitron', sans-serif;
    color: var(--neon-cyan) !important;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.cyber-header {
    border: 1px solid var(--neon-cyan);
    background: linear-gradient(135deg, rgba(13, 16, 33, 0.94), rgba(22, 11, 34, 0.94));
    padding: 1rem 1.3rem;
    margin-bottom: 1rem;
    clip-path: polygon(0 0, calc(100% - 16px) 0, 100% 16px, 100% 100%, 16px 100%, 0 calc(100% - 16px));
    box-shadow: 0 0 18px rgba(0, 243, 255, 0.14);
}

.cyber-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: 3px;
    margin: 0;
    color: #ffffff;
    text-shadow: -2px 0 var(--neon-pink), 2px 0 var(--neon-cyan);
}

.cyber-subtitle {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.8rem;
    color: var(--neon-cyan);
    margin-top: 0.25rem;
    letter-spacing: 1px;
}

.cyber-badge {
    display: inline-block;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.72rem;
    padding: 0.18rem 0.55rem;
    margin-top: 0.55rem;
    border: 1px solid var(--neon-yellow);
    color: var(--neon-yellow);
    background: rgba(252, 238, 10, 0.08);
    text-transform: uppercase;
    letter-spacing: 1.2px;
}

.cyber-badge.online {
    border-color: var(--neon-cyan);
    color: var(--neon-cyan);
    background: rgba(0, 243, 255, 0.1);
}

.search-box {
    background: rgba(10, 13, 28, 0.92);
    border: 1px solid rgba(0, 243, 255, 0.35);
    border-left: 4px solid var(--neon-yellow);
    padding: 0.85rem 1rem;
    border-radius: 4px;
    margin: 0.5rem 0 1rem 0;
}

div[data-testid="stChatMessage"] {
    background: rgba(13, 16, 33, 0.86);
    border: 1px solid rgba(0, 243, 255, 0.28);
    border-left: 4px solid var(--neon-cyan);
    border-radius: 4px;
    padding: 0.8rem 1rem;
    margin-bottom: 0.75rem;
    font-size: 1.03rem;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    border-color: rgba(255, 0, 127, 0.32);
    border-left: 4px solid var(--neon-pink);
}

.stButton > button, .stDownloadButton > button {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 0.68rem !important;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    color: var(--neon-cyan) !important;
    background: rgba(0, 243, 255, 0.06) !important;
    border: 1px solid rgba(0, 243, 255, 0.65) !important;
    border-radius: 2px !important;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background: var(--neon-cyan) !important;
    color: #07080f !important;
}

.stButton > button:disabled, .stDownloadButton > button:disabled {
    opacity: 0.35 !important;
    border-color: #475569 !important;
    color: #64748b !important;
}

div[data-testid="stChatInput"] textarea,
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    background-color: #0a0d1c !important;
    color: #f8fafc !important;
    border: 1px solid rgba(0, 243, 255, 0.4) !important;
    font-family: 'Share Tech Mono', monospace !important;
}

div[data-testid="stChatInput"] textarea:focus,
div[data-testid="stTextInput"] input:focus {
    border-color: var(--neon-pink) !important;
    box-shadow: 0 0 12px rgba(255, 0, 127, 0.35) !important;
}

div[data-testid="stMetric"] {
    background: rgba(0, 243, 255, 0.05);
    border: 1px solid rgba(0, 243, 255, 0.22);
    padding: 0.45rem 0.65rem;
    border-radius: 3px;
}

div[data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    color: var(--neon-yellow) !important;
    font-size: 1.1rem !important;
}
</style>
"""

st.markdown(CYBERPUNK_CSS, unsafe_allow_html=True)

AI_MODELS = {
    "Free // Gemini 4 Hydrogen (Veloce)": "gemini-4-hydrogen",
    "Free // Gemini 3.8 Flash (Bilanciato)": "gemini-3.8-flash",
    "Free // Gemini 3.5 Flash-Lite (Leggero)": "gemini-3.5-flash-lite",
    "Max Power // Gemini 4 Carbon (Paid API)": "gemini-4-carbon",
    "Pro Coding // Gemini 4 Neon (Paid API)": "gemini-4-neon",
    "Deep Pro // Gemini 3.1 Pro Preview": "gemini-3.1-pro-preview",
}

PRESETS = {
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
    "Netrunner // Generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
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

DEPTH_MODES = {
    "Flash": " Sii ultra-sintetico e diretto, senza giri di parole inutili.",
    "Analisi Profonda": " Fornisci una spiegazione completa, ben strutturata, con passaggi dettagliati ed esempi.",
}

QUICK_ACTIONS = {
    "📐 Passaggi & Formula": (
        "Risolvi o spiega l'ultimo problema/argomento mostrando formule in LaTeX, "
        "tutti i passaggi intermedi e il risultato finale verificato."
    ),
    "📝 Esercizio Simile": (
        "Crea un esercizio simile a quello appena trattato (di difficoltà equivalente) con soluzione "
        "passo passo in fondo."
    ),
    "🗺️ Schema / Mappa": (
        "Crea uno schema riassuntivo chiaro e ordinato dei concetti e delle formule/date chiave "
        "dell'ultimo argomento o file."
    ),
    "🔍 Controlla Errori": (
        "Controlla l'ultimo svolgimento, testo o foto inviata: individua eventuali errori di calcolo, "
        "concetto o unità di misura e mostra la correzione."
    ),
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

if "live_search_result" not in st.session_state:
    st.session_state.live_search_result = None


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


@st.cache_resource
def get_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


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


def extract_sources(response) -> list[str]:
    sources: list[str] = []
    candidates = getattr(response, "candidates", None) or []
    for cand in candidates:
        meta = getattr(cand, "grounding_metadata", None)
        chunks = getattr(meta, "grounding_chunks", None) or []
        for ch in chunks:
            web = getattr(ch, "web", None)
            uri = getattr(web, "uri", None) if web else None
            title = getattr(web, "title", None) if web else None
            if uri and uri not in sources:
                sources.append(f"[{title or uri}]({uri})")
    return sources


def execute_live_web_search(
    client: genai.Client,
    model_id: str,
    query: str,
    temperature: float,
) -> tuple[str, list[str]]:
    resp = client.models.generate_content(
        model=model_id,
        contents=(
            f"Cerca sul web informazioni aggiornate su: {query}\n"
            "Rispondi in italiano in modo chiaro, sintetico e ordinato, indicando date o dettagli rilevanti."
        ),
        config=types.GenerateContentConfig(
            system_instruction="Sei un assistente di ricerca web preciso e aggiornato in italiano.",
            temperature=temperature,
            tools=[types.Tool(google_search=types.GoogleSearch())],
        ),
    )
    return resp.text or "Nessun risultato testuale trovato.", extract_sources(resp)


def run_generation(
    client: genai.Client,
    model_id: str,
    contents: list[types.Content],
    system_instruction: str,
    temperature: float,
    use_web_search: bool,
):
    tools = [types.Tool(google_search=types.GoogleSearch())] if use_web_search else None
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        tools=tools,
    )

    if use_web_search:
        resp = client.models.generate_content(
            model=model_id,
            contents=contents,
            config=config,
        )
        text = resp.text or ""
        sources = extract_sources(resp)
        if sources:
            text += "\n\n**Fonti web:** " + " · ".join(sources[:5])
        return text, False

    response_stream = client.models.generate_content_stream(
        model=model_id,
        contents=contents,
        config=config,
    )

    def _stream():
        for chunk in response_stream:
            if chunk.text:
                yield chunk.text

    return _stream(), True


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


def try_fetch_amazon_price(url: str) -> tuple[float | None, str]:
    if not url.strip():
        return None, "Inserisci un URL prodotto."
    try:
        req = urllib.request.Request(
            url.strip(),
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        matches = re.findall(r"(?:€|EUR)\s*([0-9]{1,4}(?:[.,][0-9]{2})?)", html)
        for raw in matches:
            val = float(raw.replace(",", "."))
            if 1.0 <= val <= 15000.0:
                return val, "Prezzo rilevato automaticamente."
        return None, "Prezzo non leggibile automaticamente: inseriscilo a mano."
    except Exception:
        return None, "Controllo automatico bloccato dal sito: inserisci il prezzo a mano."


def render_generation_output(
    client: genai.Client,
    model_id: str,
    contents: list[types.Content],
    system_instruction: str,
    temperature: float,
    use_web_search: bool,
) -> str:
    output, is_stream = run_generation(
        client, model_id, contents, system_instruction, temperature, use_web_search
    )
    if is_stream:
        reply = st.write_stream(output)
        return reply or "Nessun segnale testuale ricevuto dal nodo."
    st.markdown(output)
    return output or "Nessun segnale testuale ricevuto dal nodo."


def run_assistant_turn(
    chat: dict,
    user_text: str,
    attachments: list[dict],
    clean_key: str,
    model_id: str,
    memory_turns: int,
    system_instruction: str,
    temperature: float,
    use_web_search: bool,
) -> None:
    update_chat_title_if_needed(chat, user_text)
    chat["messages"].append({"role": "user", "content": user_text, "attachments": attachments})

    with st.chat_message("user", avatar="🦾"):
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

    with st.chat_message("assistant", avatar="⚡"):
        try:
            reply = render_generation_output(
                client, model_id, contents, system_instruction, temperature, use_web_search
            )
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
                    "Se hai selezionato un modello 'Paid API' su una chiave gratuita, "
                    "passa a un modello 'Free //' nella sidebar."
                )
            elif use_web_search:
                st.error(
                    f"WEB SEARCH ERROR: {error_text}\n\n"
                    "Se la tua chiave non supporta Google Search Grounding su questo modello, "
                    "disattiva 'WEB SEARCH IN CHAT' o cambia livello AI."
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
        help="Chiave API personale da aistudio.google.com; resta solo nella sessione browser.",
    )

    model_label = st.selectbox("LIVELLO AI", list(AI_MODELS.keys()))
    active_model_id = AI_MODELS[model_label]

    use_web_search = st.checkbox(
        "WEB SEARCH IN CHAT",
        value=False,
        help="Abilita la ricerca Google anche durante i normali messaggi della chat.",
    )

    preset_choice = st.selectbox("MODULO", list(PRESETS.keys()))
    depth_choice = st.radio("DETTAGLIO", list(DEPTH_MODES.keys()), horizontal=True)

    if preset_choice == "Custom // Personalizzato":
        base_instruction = st.text_area(
            "Direttiva personalizzata",
            value="Rispondi in modo chiaro, pratico e sintetico in italiano.",
        )
    else:
        base_instruction = PRESETS[preset_choice]

    system_instruction = f"{base_instruction}{DEPTH_MODES[depth_choice]}".strip()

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
                st.success("Backup ripristinato.")
                st.rerun()
            except Exception as e:
                st.error(f"Backup non valido: {e}")

clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

search_tag = " · WEB SEARCH ON" if use_web_search else ""
status_html = (
    f'<span class="cyber-badge online">● ONLINE // {active_model_id.upper()}{search_tag}</span>'
    if clean_key
    else '<span class="cyber-badge">▲ STANDBY // INSERISCI GEMINI API KEY</span>'
)

st.markdown(
    f"""
    <div class="cyber-header">
        <div class="cyber-title">ALDO'S AI</div>
        <div class="cyber-subtitle">CYBER TERMINAL // WEB SEARCH LIVE + MULTI-TIER ENGINE</div>
        {status_html}
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_tracker = st.tabs(["NEURAL CHAT", "PRICE TRACKER"])

with tab_chat:
    st.markdown("**🌐 WEB SEARCH (LIVE)**")
    ws_col1, ws_col2 = st.columns([5, 1])
    web_query = ws_col1.text_input(
        "Cerca sul web in tempo reale",
        placeholder="Es. ultime notizie, risultati, quote o info aggiornate...",
        label_visibility="collapsed",
    ).strip()
    run_web_btn = ws_col2.button("CERCA", use_container_width=True)

    if run_web_btn:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        elif not web_query:
            st.warning("Scrivi qualcosa da cercare sul web.")
        else:
            client = get_client(clean_key)
            st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
            try:
                ans_text, src_list = execute_live_web_search(
                    client, active_model_id, web_query, temperature
                )
                st.session_state.live_search_result = {
                    "query": web_query,
                    "answer": ans_text,
                    "sources": src_list,
                }
            except Exception as e:
                st.error(f"WEB SEARCH ERROR: {e}")

    if st.session_state.live_search_result:
        res_data = st.session_state.live_search_result
        st.markdown('<div class="search-box">', unsafe_allow_html=True)
        st.markdown(f"**Risultato Web Search:** *{res_data['query']}*")
        st.markdown(res_data["answer"])
        if res_data["sources"]:
            st.markdown("**Fonti:** " + " · ".join(res_data["sources"][:5]))
        b_send, b_clear = st.columns(2)
        with b_send:
            if st.button("INVIA RISULTATO IN CHAT", use_container_width=True):
                combined = f"Ricerca web su **{res_data['query']}**:\n\n{res_data['answer']}"
                if res_data["sources"]:
                    combined += "\n\nFonti: " + " · ".join(res_data["sources"][:5])
                update_chat_title_if_needed(active_chat, f"Web: {res_data['query']}")
                active_chat["messages"].append({"role": "assistant", "content": combined})
                st.session_state.live_search_result = None
                st.rerun()
        with b_clear:
            if st.button("CHIUDI RICERCA", use_container_width=True):
                st.session_state.live_search_result = None
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.divider()

    for msg in active_chat["messages"]:
        avatar = "🦾" if msg["role"] == "user" else "⚡"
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
            with st.chat_message("assistant", avatar="⚡"):
                try:
                    reply = render_generation_output(
                        client, active_model_id, contents, system_instruction, temperature, use_web_search
                    )
                    active_chat["messages"].append({"role": "assistant", "content": reply})
                    st.rerun()
                except Exception as e:
                    st.error(f"SYSTEM ERROR: {e}")

    q_cols = st.columns(len(QUICK_ACTIONS))
    triggered_quick_prompt = None
    for idx, (label, q_prompt) in enumerate(QUICK_ACTIONS.items()):
        with q_cols[idx]:
            if st.button(label, key=f"quick_{idx}", disabled=not bool(active_chat["messages"]), use_container_width=True):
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
                use_web_search,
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
                    use_web_search,
                )

    submission = st.chat_input(
        "Scrivi un problema di matematica/fisica, una domanda scolastica o allega foto/PDF...",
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
                use_web_search,
            )

with tab_tracker:
    st.subheader("Price Tracker // Monitoraggio & Confronto")

    with st.form("add_tracker_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        prod_name = c1.text_input("Prodotto", placeholder="Es. Cuffie Sony WH-1000XM5")
        prod_url = c2.text_input("URL (opzionale)", placeholder="https://www.amazon.it/dp/...")
        target_price = c3.number_input("Target (€)", min_value=0.5, max_value=20000.0, value=199.0, step=1.0)

        manual_price = st.number_input(
            "Prezzo attuale (€) — da usare se il controllo automatico viene bloccato",
            min_value=0.0,
            max_value=20000.0,
            value=0.0,
            step=0.5,
        )
        auto_fetch = st.checkbox("Prova lettura automatica dall'URL", value=True)
        submitted_track = st.form_submit_button("AGGIUNGI / REGISTRA")

    if submitted_track:
        if not prod_name.strip():
            st.warning("Inserisci il nome del prodotto.")
        else:
            detected_price, status_msg = (try_fetch_amazon_price(prod_url) if (auto_fetch and prod_url.strip()) else (None, ""))
            final_price = detected_price if detected_price is not None else (manual_price if manual_price > 0 else None)
            if final_price is None:
                st.warning("Inserisci un prezzo attuale maggiore di 0 €.")
            else:
                key_id = prod_name.strip()
                now_str = datetime.datetime.now().strftime("%d/%m %H:%M")
                if key_id not in st.session_state.price_items:
                    st.session_state.price_items[key_id] = {"url": prod_url.strip(), "target": float(target_price), "history": []}
                else:
                    st.session_state.price_items[key_id]["target"] = float(target_price)
                    if prod_url.strip():
                        st.session_state.price_items[key_id]["url"] = prod_url.strip()

                st.session_state.price_items[key_id]["history"].append({"data": now_str, "prezzo": float(final_price)})
                st.success(f"Registrato {key_id}: {final_price:.2f} € ({status_msg or 'manuale'}).")

    all_prod_names = list(st.session_state.price_items.keys())
    visible_prod_names = [
        p for p in all_prod_names if not filter_query or filter_query in p.lower()
    ]

    if not all_prod_names:
        st.info("Nessun prodotto monitorato.")
    elif not visible_prod_names:
        st.info("Nessun prodotto corrisponde al filtro nella sidebar.")
    else:
        selected_prod = st.selectbox("Seleziona prodotto", visible_prod_names)
        item = st.session_state.price_items[selected_prod]
        hist = item["history"]
        latest_price = hist[-1]["prezzo"]
        target = item["target"]
        diff = latest_price - target

        k1, k2, k3 = st.columns(3)
        k1.metric("ATTUALE", f"{latest_price:.2f} €")
        k2.metric("TARGET", f"{target:.2f} €")
        k3.metric("SCOSTAMENTO", f"{diff:+.2f} €")

        if latest_price <= target:
            st.success(f"Target raggiunto ({latest_price:.2f} € <= {target:.2f} €).")
        else:
            st.info(f"Sopra il target di {diff:.2f} €.")

        if item.get("url"):
            st.markdown(f"**Link:** [{item['url']}]({item['url']})")

        st.line_chart({row["data"]: row["prezzo"] for row in hist}, height=210)

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("ANALIZZA CON AI", use_container_width=True):
                if not clean_key:
                    st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
                else:
                    advice_prompt = (
                        f"Analizza in italiano il prodotto '{selected_prod}': prezzo attuale {latest_price:.2f} €, "
                        f"target {target:.2f} €, storico {hist}. Conviene comprare ora o aspettare?"
                    )
                    update_chat_title_if_needed(active_chat, f"Tracker: {selected_prod}")
                    active_chat["messages"].append({"role": "user", "content": advice_prompt})
                    client = get_client(clean_key)
                    st.session_state.last_call_time = datetime.datetime.now().strftime("%H:%M:%S")
                    try:
                        reply = render_generation_output(
                            client,
                            active_model_id,
                            build_contents(active_chat["messages"], memory_turns),
                            system_instruction,
                            temperature,
                            use_web_search,
                        )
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
                        reply = render_generation_output(
                            client,
                            active_model_id,
                            build_contents(active_chat["messages"], memory_turns),
                            system_instruction,
                            temperature,
                            use_web_search,
                        )
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Confronto aggiunto nella scheda NEURAL CHAT.")
                    except Exception as e:
                        st.error(f"Errore: {e}")