import datetime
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
        linear-gradient(rgba(0, 243, 255, 0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 243, 255, 0.04) 1px, transparent 1px),
        radial-gradient(circle at 15% 15%, rgba(255, 0, 127, 0.14), transparent 40%),
        radial-gradient(circle at 85% 80%, rgba(0, 243, 255, 0.14), transparent 40%);
    background-size: 36px 36px, 36px 36px, 100% 100%, 100% 100%;
    color: var(--text-main);
    font-family: 'Rajdhani', sans-serif;
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    background: repeating-linear-gradient(
        0deg,
        rgba(0, 0, 0, 0.15) 0px,
        rgba(0, 0, 0, 0.15) 1px,
        transparent 1px,
        transparent 3px
    );
    pointer-events: none;
    z-index: 9999;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090b16 0%, #0e1226 100%);
    border-right: 1px solid rgba(0, 243, 255, 0.35);
    box-shadow: 4px 0 24px rgba(0, 243, 255, 0.08);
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
    background: linear-gradient(135deg, rgba(13, 16, 33, 0.92), rgba(24, 10, 36, 0.92));
    padding: 1.1rem 1.35rem;
    margin-bottom: 1rem;
    clip-path: polygon(0 0, calc(100% - 18px) 0, 100% 18px, 100% 100%, 18px 100%, 0 calc(100% - 18px));
    box-shadow: 0 0 22px rgba(0, 243, 255, 0.18), inset 0 0 16px rgba(255, 0, 127, 0.12);
}

.cyber-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: 3px;
    margin: 0;
    color: #ffffff;
    text-shadow:
        -2px 0 var(--neon-pink),
        2px 0 var(--neon-cyan),
        0 0 18px rgba(0, 243, 255, 0.65);
}

.cyber-subtitle {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.82rem;
    color: var(--neon-cyan);
    margin-top: 0.3rem;
    letter-spacing: 1px;
}

.cyber-badge {
    display: inline-block;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.74rem;
    padding: 0.2rem 0.6rem;
    margin-top: 0.6rem;
    border: 1px solid var(--neon-yellow);
    color: var(--neon-yellow);
    background: rgba(252, 238, 10, 0.08);
    text-transform: uppercase;
    letter-spacing: 1.5px;
}

.cyber-badge.online {
    border-color: var(--neon-cyan);
    color: var(--neon-cyan);
    background: rgba(0, 243, 255, 0.1);
}

div[data-testid="stChatMessage"] {
    background: rgba(13, 16, 33, 0.85);
    border: 1px solid rgba(0, 243, 255, 0.35);
    border-left: 4px solid var(--neon-cyan);
    border-radius: 4px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 14px rgba(0, 243, 255, 0.08);
    font-size: 1.04rem;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    border-color: rgba(255, 0, 127, 0.4);
    border-left: 4px solid var(--neon-pink);
    box-shadow: 0 0 14px rgba(255, 0, 127, 0.08);
}

.stButton > button, .stDownloadButton > button {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 0.70rem !important;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    color: var(--neon-cyan) !important;
    background: rgba(0, 243, 255, 0.07) !important;
    border: 1px solid var(--neon-cyan) !important;
    border-radius: 2px !important;
    transition: all 0.2s ease-in-out !important;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background: var(--neon-cyan) !important;
    color: #07080f !important;
    box-shadow: 0 0 16px var(--neon-cyan);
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
    border: 1px solid rgba(0, 243, 255, 0.45) !important;
    font-family: 'Share Tech Mono', monospace !important;
}

div[data-testid="stChatInput"] textarea:focus,
div[data-testid="stTextInput"] input:focus {
    border-color: var(--neon-pink) !important;
    box-shadow: 0 0 12px rgba(255, 0, 127, 0.35) !important;
}

div[data-testid="stMetric"] {
    background: rgba(0, 243, 255, 0.05);
    border: 1px solid rgba(0, 243, 255, 0.25);
    padding: 0.45rem 0.65rem;
    border-radius: 3px;
}

div[data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    color: var(--neon-yellow) !important;
    font-size: 1.15rem !important;
}
</style>
"""

st.markdown(CYBERPUNK_CSS, unsafe_allow_html=True)

PRESETS = {
    "Netrunner // Generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
    "Cyber-Tutor // Spiegazioni": "Spiega ogni argomento in modo semplice, passo passo e con esempi concreti in italiano.",
    "Code-Hacker // Programmazione": "Sei un programmatore esperto. Fornisci codice pulito, commentato e spiegazioni essenziali in italiano.",
    "Optic-Scanner // Analisi Immagini e PDF": "Analizza immagini e documenti in modo accurato, ordinato e utile, segnalando dettagli rilevanti ed eventuali incertezze in italiano.",
    "Data-Synth // Riassunti": "Riassumi, riscrivi o migliora i testi mantenendo chiarezza, precisione e tono naturale in italiano.",
    "Custom // Personalizzato": "",
}

QUICK_ACTIONS = {
    "⚡ Riassumi in 3 punti": "Riassumi in 3 punti elenco chiari e sintetici ciò di cui stavamo parlando o l'ultimo contenuto inviato.",
    "🧠 Spiega semplice": "Spiega l'ultimo argomento o file in modo ultra semplice con un esempio pratico.",
    "🐞 Trova bug / migliora": "Analizza l'ultimo codice o testo inviato, individua eventuali errori e proponi una versione migliorata.",
    "🌐 Traduci EN ↔ IT": "Traduci l'ultimo messaggio o documento allegato (dall'inglese all'italiano, o dall'italiano all'inglese se già in italiano).",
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
                        text=f"\n--- FILE ALLEGATO: {att['name']} ---\n{att['text']}\n--- FINE FILE ---"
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
    contents: list[types.Content],
    system_instruction: str,
    temperature: float,
):
    response_stream = client.models.generate_content_stream(
        model="gemini-3.5-flash-lite",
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
    lines = [f"# LOG TERMINALE // {title}\n"]
    for m in messages:
        autore = "USER" if m["role"] == "user" else "ALDO'S AI"
        lines.append(f"### [{autore}]")
        if m.get("attachments"):
            nomi = ", ".join(att.get("name", "file") for att in m["attachments"])
            lines.append(f"*Allegati: {nomi}*")
        lines.append(m.get("content", "") + "\n")
    return "\n".join(lines)


def prepare_uploaded_attachments(files: list) -> list[dict]:
    prepared = []
    for f in files:
        name = f.name
        mime = f.type or "application/octet-stream"
        raw_bytes = f.getvalue()
        if mime in IMAGE_MIMES:
            prepared.append(
                {"kind": "image", "name": name, "mime_type": mime, "bytes": raw_bytes}
            )
        elif mime == "application/pdf" or name.lower().endswith(".pdf"):
            prepared.append(
                {"kind": "pdf", "name": name, "mime_type": "application/pdf", "bytes": raw_bytes}
            )
        elif mime.startswith("text/") or name.lower().endswith(TEXT_EXTS):
            decoded = raw_bytes.decode("utf-8", errors="replace")[:30000]
            prepared.append(
                {"kind": "text_doc", "name": name, "mime_type": "text/plain", "text": decoded}
            )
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
                return val, "Prezzo rilevato automaticamente dalla pagina."
        return None, "Pagina raggiunta ma prezzo non leggibile automaticamente (inseriscilo a mano)."
    except Exception:
        return None, "Amazon ha bloccato il controllo automatico dal server: inserisci il prezzo rilevato a mano."


def run_assistant_turn(
    chat: dict,
    user_text: str,
    attachments: list[dict],
    clean_key: str,
    memory_turns: int,
    system_instruction: str,
    temperature: float,
) -> None:
    update_chat_title_if_needed(chat, user_text)
    user_msg = {
        "role": "user",
        "content": user_text,
        "attachments": attachments,
    }
    chat["messages"].append(user_msg)

    with st.chat_message("user", avatar="🦾"):
        for att in attachments:
            if att["kind"] == "image":
                st.image(att["bytes"], caption=att["name"], use_container_width=True)
            elif att["kind"] == "audio":
                st.audio(att["bytes"], format=att["mime_type"])
            else:
                st.caption(f"📎 Allegato: **{att['name']}**")
        st.markdown(user_text)

    client = get_client(clean_key)
    contents = build_contents(chat["messages"], memory_turns)

    with st.chat_message("assistant", avatar="⚡"):
        try:
            reply = st.write_stream(
                generate_stream(client, contents, system_instruction, temperature)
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
                    "OVERLOAD [ERRORE 429]: limite temporaneo richieste raggiunto sulla chiave in uso. "
                    "Attendi 60 secondi prima del prossimo invio."
                )
            else:
                st.error(f"SYSTEM ERROR: {error_text}")


active_chat = get_active_chat()

with st.sidebar:
    st.header("STORICO CHAT")
    if st.button("+ NUOVA CHAT", use_container_width=True):
        new_c = make_chat(f"Sessione #{len(st.session_state.chats) + 1:02d}")
        st.session_state.chats.insert(0, new_c)
        st.session_state.active_chat_id = new_c["id"]
        st.rerun()

    for idx, chat in enumerate(st.session_state.chats):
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
                help="Elimina questa chat",
            ):
                st.session_state.chats.pop(idx)
                if is_current:
                    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                st.rerun()

    with st.expander("✏️ Rinomina chat attiva"):
        new_title = st.text_input("Nuovo nome sessione", value=active_chat["title"])
        if st.button("SALVA NOME", use_container_width=True) and new_title.strip():
            active_chat["title"] = new_title.strip()[:32]
            st.rerun()

    st.divider()
    st.header("SYS // CONFIG")
    st.info(
        "**PROTOCOLLO ACCESSO:**\n"
        "1. Genera una chiave gratuita su `aistudio.google.com`.\n"
        "2. Inseriscila qui sotto: ogni utente usa solo la propria quota.\n"
        "3. Zero salvataggi su server, zero costi per il gestore."
    )

    api_key = st.text_input(
        "GEMINI API KEY",
        type="password",
        placeholder="AIzaSy...",
        help="Resta esclusivamente nella memoria temporanea del tuo browser.",
    )

    preset_choice = st.selectbox("MODULO NEURALE", list(PRESETS.keys()))
    if preset_choice == "Custom // Personalizzato":
        system_instruction = st.text_area(
            "Direttiva di sistema",
            value="Rispondi in modo chiaro, pratico e sintetico in italiano.",
        )
    else:
        system_instruction = PRESETS[preset_choice]
        st.caption(f"Direttiva: *{system_instruction}*")

    temperature = st.slider(
        "ENTROPIA / CREATIVITÀ",
        min_value=0.0,
        max_value=1.5,
        value=0.7,
        step=0.1,
    )

    memory_turns = st.slider(
        "BUFFER MEMORIA (MESSAGGI)",
        min_value=2,
        max_value=12,
        value=6,
        step=2,
    )

    st.divider()
    total_chars = sum(len(m.get("content", "")) for m in active_chat["messages"])
    approx_tokens = total_chars // 4
    m1, m2 = st.columns(2)
    m1.metric("PACCHETTI", len(active_chat["messages"]))
    m2.metric("TOKEN ~", approx_tokens)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("WIPE CHAT", use_container_width=True):
            active_chat["messages"] = []
            st.rerun()
    with col2:
        can_regen = (
            len(active_chat["messages"]) >= 2
            and active_chat["messages"][-1]["role"] == "assistant"
        )
        regenerate_clicked = st.button(
            "RE-GEN",
            disabled=not can_regen,
            use_container_width=True,
        )

    md_export = format_chat_markdown(active_chat["messages"], active_chat["title"])
    st.download_button(
        "EXPORT LOG (.MD)",
        data=md_export,
        file_name=f"aldos_ai_{active_chat['id']}.md",
        mime="text/markdown",
        disabled=not bool(active_chat["messages"]),
        use_container_width=True,
    )

clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

status_html = (
    '<span class="cyber-badge online">● LINK ATTIVO // CHIAVE PERSONALE RILEVATA</span>'
    if clean_key
    else '<span class="cyber-badge">▲ STANDBY // INSERISCI GEMINI API KEY NELLA SIDEBAR</span>'
)

st.markdown(
    f"""
    <div class="cyber-header">
        <div class="cyber-title">ALDO'S AI</div>
        <div class="cyber-subtitle">NEURAL INTERFACE v3.5 // VOICE + PDF/FOTO + MULTI-CHAT + AMAZON TRACKER</div>
        {status_html}
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_tracker = st.tabs(["💬 CHAT, FOTO, PDF & VOCE", "🛒 AMAZON PRICE TRACKER"])

with tab_chat:
    for msg in active_chat["messages"]:
        avatar = "🦾" if msg["role"] == "user" else "⚡"
        with st.chat_message(msg["role"], avatar=avatar):
            for att in msg.get("attachments", []):
                if att["kind"] == "image":
                    st.image(att["bytes"], caption=att["name"], use_container_width=True)
                elif att["kind"] == "audio":
                    st.audio(att["bytes"], format=att["mime_type"])
                else:
                    st.caption(f"📎 Allegato: **{att['name']}**")
            if msg.get("content"):
                st.markdown(msg["content"])

    if regenerate_clicked:
        if not clean_key:
            st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
        else:
            active_chat["messages"].pop()
            client = get_client(clean_key)
            contents = build_contents(active_chat["messages"], memory_turns)
            with st.chat_message("assistant", avatar="⚡"):
                try:
                    reply = st.write_stream(
                        generate_stream(client, contents, system_instruction, temperature)
                    )
                    if not reply:
                        reply = "Nessun segnale testuale ricevuto dal nodo."
                        st.markdown(reply)
                    active_chat["messages"].append({"role": "assistant", "content": reply})
                    st.rerun()
                except Exception as e:
                    error_text = str(e)
                    if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                        st.error(
                            "OVERLOAD [ERRORE 429]: limite temporaneo richieste raggiunto sulla chiave in uso. "
                            "Attendi 60 secondi prima del prossimo invio."
                        )
                    else:
                        st.error(f"SYSTEM ERROR: {error_text}")

    st.caption("AZIONI RAPIDE:")
    q_cols = st.columns(len(QUICK_ACTIONS))
    triggered_quick_prompt = None
    for idx, (label, q_prompt) in enumerate(QUICK_ACTIONS.items()):
        with q_cols[idx]:
            if st.button(
                label,
                key=f"quick_{idx}",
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
                memory_turns,
                system_instruction,
                temperature,
            )

    with st.expander("🎙️ COMANDO VOCALE (MICROFONO)"):
        voice_data = st.audio_input(
            "Registra un messaggio vocale per ALDO'S AI",
            key=f"voice_rec_{st.session_state.voice_counter}",
        )
        if voice_data is not None and st.button("INVIA MESSAGGIO VOCALE", use_container_width=True):
            if not clean_key:
                st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
            else:
                audio_att = [
                    {
                        "kind": "audio",
                        "name": "messaggio_vocale.wav",
                        "mime_type": voice_data.type or "audio/wav",
                        "bytes": voice_data.getvalue(),
                    }
                ]
                st.session_state.voice_counter += 1
                run_assistant_turn(
                    active_chat,
                    "Ascolta questo messaggio vocale e rispondi in italiano in modo chiaro e utile.",
                    audio_att,
                    clean_key,
                    memory_turns,
                    system_instruction,
                    temperature,
                )

    submission = st.chat_input(
        "Scrivi un messaggio o clicca l'icona allegati a destra per foto, PDF o file di testo...",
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
            effective_prompt = prompt_text or "Analizza i file allegati in dettaglio in italiano."
            run_assistant_turn(
                active_chat,
                effective_prompt,
                prepared_atts,
                clean_key,
                memory_turns,
                system_instruction,
                temperature,
            )

with tab_tracker:
    st.subheader("Amazon Price Tracker // Monitoraggio Prezzi, Grafico & Confronto AI")
    st.caption(
        "Registra prodotti con prezzo target, prova la lettura automatica o registra rilevazioni manuali "
        "per visualizzare l'andamento storico e confrontare le offerte con ALDO'S AI."
    )

    with st.form("add_tracker_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        prod_name = c1.text_input("Nome prodotto", placeholder="Es. Cuffie Sony WH-1000XM5")
        prod_url = c2.text_input("Link Amazon (opzionale)", placeholder="https://www.amazon.it/dp/...")
        target_price = c3.number_input("Prezzo target (€)", min_value=0.5, max_value=20000.0, value=199.0, step=1.0)

        manual_price = st.number_input(
            "Prezzo attuale rilevato (€) — usa questo se Amazon blocca il server",
            min_value=0.0,
            max_value=20000.0,
            value=0.0,
            step=0.5,
        )
        auto_fetch = st.checkbox("Tenta lettura automatica dall'URL all'aggiunta", value=True)
        submitted_track = st.form_submit_button("AGGIUNGI / REGISTRA PREZZO")

    if submitted_track:
        if not prod_name.strip():
            st.warning("Inserisci almeno il nome del prodotto.")
        else:
            detected_price = None
            status_msg = ""
            if auto_fetch and prod_url.strip():
                detected_price, status_msg = try_fetch_amazon_price(prod_url)

            final_price = detected_price if detected_price is not None else (manual_price if manual_price > 0 else None)
            if final_price is None:
                st.warning("Inserisci un prezzo attuale > 0 € oppure disattiva/controlla l'URL.")
            else:
                key_id = prod_name.strip()
                now_str = datetime.datetime.now().strftime("%d/%m %H:%M")
                if key_id not in st.session_state.price_items:
                    st.session_state.price_items[key_id] = {
                        "url": prod_url.strip(),
                        "target": float(target_price),
                        "history": [],
                    }
                else:
                    st.session_state.price_items[key_id]["target"] = float(target_price)
                    if prod_url.strip():
                        st.session_state.price_items[key_id]["url"] = prod_url.strip()

                st.session_state.price_items[key_id]["history"].append(
                    {"data": now_str, "prezzo": float(final_price)}
                )
                st.success(f"Registrato {key_id}: {final_price:.2f} € ({status_msg or 'rilevazione manuale'}).")

    if not st.session_state.price_items:
        st.info("Nessun prodotto ancora monitorato. Aggiungine uno dal modulo qui sopra.")
    else:
        selected_prod = st.selectbox("Prodotto monitorato", list(st.session_state.price_items.keys()))
        item = st.session_state.price_items[selected_prod]
        hist = item["history"]
        latest_price = hist[-1]["prezzo"]
        target = item["target"]
        diff = latest_price - target

        k1, k2, k3 = st.columns(3)
        k1.metric("PREZZO ATTUALE", f"{latest_price:.2f} €")
        k2.metric("PREZZO TARGET", f"{target:.2f} €")
        k3.metric("SCOSTAMENTO", f"{diff:+.2f} €")

        if latest_price <= target:
            st.success(f"🎯 SOGLIA RAGGIUNTA! Il prezzo attuale ({latest_price:.2f} €) è entro il target di {target:.2f} €.")
        else:
            st.info(f"⏳ Sopra il target di {diff:.2f} € rispetto alla soglia desiderata.")

        if item.get("url"):
            st.markdown(f"**Link prodotto:** [{item['url']}]({item['url']})")

        chart_data = {row["data"]: row["prezzo"] for row in hist}
        st.line_chart(chart_data, height=220)

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("CHIEDI CONSIGLIO AD ALDO'S AI", use_container_width=True):
                if not clean_key:
                    st.warning("Inserisci prima la tua Gemini API Key nella barra laterale.")
                else:
                    advice_prompt = (
                        f"Analizza questo monitoraggio prezzo in italiano: prodotto '{selected_prod}', "
                        f"prezzo attuale {latest_price:.2f} €, prezzo target {target:.2f} €, "
                        f"storico rilevazioni: {hist}. Dammi un parere rapido su se conviene comprare o attendere."
                    )
                    update_chat_title_if_needed(active_chat, f"Tracker: {selected_prod}")
                    active_chat["messages"].append({"role": "user", "content": advice_prompt})
                    client = get_client(clean_key)
                    try:
                        chunks = list(
                            generate_stream(
                                client,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                            )
                        )
                        reply = "".join(chunks) or "Nessuna risposta."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Analisi aggiunta nella scheda 'CHAT, FOTO, PDF & VOCE'!")
                    except Exception as e:
                        st.error(f"Errore durante l'analisi: {e}")
        with col_b:
            if st.button("RIMUOVI PRODOTTO", use_container_width=True):
                del st.session_state.price_items[selected_prod]
                st.rerun()

        if len(st.session_state.price_items) >= 2:
            st.divider()
            st.subheader("⚔️ Confronto AI tra 2 prodotti monitorati")
            prod_keys = list(st.session_state.price_items.keys())
            cmp1, cmp2 = st.columns(2)
            p_a = cmp1.selectbox("Prodotto A", prod_keys, index=0, key="cmp_a")
            p_b = cmp2.selectbox("Prodotto B", prod_keys, index=1, key="cmp_b")
            if st.button("CONFRONTA PRODOTTI CON ALDO'S AI", use_container_width=True):
                if not clean_key:
                    st.warning("Inserisci prima la tua Gemini API Key nella barra laterale.")
                elif p_a == p_b:
                    st.warning("Seleziona due prodotti diversi per confrontarli.")
                else:
                    info_a = st.session_state.price_items[p_a]
                    info_b = st.session_state.price_items[p_b]
                    cmp_prompt = (
                        f"Confronta in italiano questi due prodotti monitorati e crea una tabella sintetica con pro, contro e rapporto qualità/prezzo:\n"
                        f"- Prodotto A: {p_a} | Prezzo attuale: {info_a['history'][-1]['prezzo']:.2f} € | Target: {info_a['target']:.2f} €\n"
                        f"- Prodotto B: {p_b} | Prezzo attuale: {info_b['history'][-1]['prezzo']:.2f} € | Target: {info_b['target']:.2f} €"
                    )
                    update_chat_title_if_needed(active_chat, f"Confronto: {p_a} vs {p_b}")
                    active_chat["messages"].append({"role": "user", "content": cmp_prompt})
                    client = get_client(clean_key)
                    try:
                        chunks = list(
                            generate_stream(
                                client,
                                build_contents(active_chat["messages"], memory_turns),
                                system_instruction,
                                temperature,
                            )
                        )
                        reply = "".join(chunks) or "Nessuna risposta."
                        active_chat["messages"].append({"role": "assistant", "content": reply})
                        st.success("Confronto completato! Aprilo nella scheda 'CHAT, FOTO, PDF & VOCE'.")
                    except Exception as e:
                        st.error(f"Errore durante il confronto: {e}")