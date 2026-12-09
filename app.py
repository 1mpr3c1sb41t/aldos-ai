import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="ALDO'S AI // CYBER TERMINAL",
    page_icon="⚡",
    layout="centered",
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
    --text-dim: #94a3b8;
}

/* Sfondo principale con griglia cyberpunk */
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

/* Effetto scanlines sottile */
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

/* Sidebar */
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

/* Banner Header HUD */
.cyber-header {
    border: 1px solid var(--neon-cyan);
    background: linear-gradient(135deg, rgba(13, 16, 33, 0.92), rgba(24, 10, 36, 0.92));
    padding: 1.2rem 1.4rem;
    margin-bottom: 1.2rem;
    position: relative;
    clip-path: polygon(0 0, calc(100% - 18px) 0, 100% 18px, 100% 100%, 18px 100%, 0 calc(100% - 18px));
    box-shadow: 0 0 22px rgba(0, 243, 255, 0.18), inset 0 0 16px rgba(255, 0, 127, 0.12);
}

.cyber-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 2.1rem;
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
    font-size: 0.85rem;
    color: var(--neon-cyan);
    margin-top: 0.35rem;
    letter-spacing: 1px;
}

.cyber-badge {
    display: inline-block;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.75rem;
    padding: 0.2rem 0.6rem;
    margin-top: 0.65rem;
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

/* Messaggi Chat */
div[data-testid="stChatMessage"] {
    background: rgba(13, 16, 33, 0.85);
    border: 1px solid rgba(0, 243, 255, 0.35);
    border-left: 4px solid var(--neon-cyan);
    border-radius: 4px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 0 14px rgba(0, 243, 255, 0.08);
    font-size: 1.05rem;
}

div[data-testid="stChatMessage"]:nth-of-type(even) {
    border-color: rgba(255, 0, 127, 0.4);
    border-left: 4px solid var(--neon-pink);
    box-shadow: 0 0 14px rgba(255, 0, 127, 0.08);
}

/* Pulsanti Cyberpunk */
.stButton > button, .stDownloadButton > button {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 0.75rem !important;
    letter-spacing: 1px;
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

/* Input di testo e Chat Input */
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

/* Metriche */
div[data-testid="stMetric"] {
    background: rgba(0, 243, 255, 0.05);
    border: 1px solid rgba(0, 243, 255, 0.25);
    padding: 0.5rem 0.75rem;
    border-radius: 3px;
}

div[data-testid="stMetricValue"] {
    font-family: 'Orbitron', sans-serif !important;
    color: var(--neon-yellow) !important;
    font-size: 1.25rem !important;
}
</style>
"""

st.markdown(CYBERPUNK_CSS, unsafe_allow_html=True)

PRESETS = {
    "Netrunner // Generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
    "Cyber-Tutor // Spiegazioni": "Spiega ogni argomento in modo semplice, passo passo e con esempi concreti in italiano.",
    "Code-Hacker // Programmazione": "Sei un programmatore esperto. Fornisci codice pulito, commentato e spiegazioni essenziali in italiano.",
    "Optic-Scanner // Analisi Immagini": "Analizza le immagini in modo accurato, ordinato e utile, segnalando dettagli rilevanti ed eventuali incertezze in italiano.",
    "Data-Synth // Riassunti": "Riassumi, riscrivi o migliora i testi mantenendo chiarezza, precisione e tono naturale in italiano.",
    "Custom // Personalizzato": "",
}

if "messages" not in st.session_state:
    st.session_state.messages = []

if "active_key" not in st.session_state:
    st.session_state.active_key = ""

if "uploader_version" not in st.session_state:
    st.session_state.uploader_version = 0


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
        for img in m.get("images", []):
            parts.append(
                types.Part.from_bytes(
                    data=img["bytes"],
                    mime_type=img["mime_type"],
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


def format_chat_markdown(messages: list[dict]) -> str:
    lines = ["# LOG TERMINALE // ALDO'S AI\n"]
    for m in messages:
        autore = "USER" if m["role"] == "user" else "ALDO'S AI"
        lines.append(f"### [{autore}]")
        if m.get("images"):
            nomi = ", ".join(img.get("name", "immagine") for img in m["images"])
            lines.append(f"*File allegati: {nomi}*")
        lines.append(m.get("content", "") + "\n")
    return "\n".join(lines)


with st.sidebar:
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

    st.divider()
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
    uploaded_files = st.file_uploader(
        "SCANNER OTTICO (IMMAGINI)",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key=f"img_uploader_{st.session_state.uploader_version}",
    )
    if uploaded_files:
        st.caption(f"File caricati nel buffer: {len(uploaded_files)}")

    st.divider()
    total_chars = sum(len(m.get("content", "")) for m in st.session_state.messages)
    approx_tokens = total_chars // 4
    m1, m2 = st.columns(2)
    m1.metric("PACCHETTI", len(st.session_state.messages))
    m2.metric("TOKEN ~", approx_tokens)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("WIPE CHAT", use_container_width=True):
            st.session_state.messages = []
            st.session_state.uploader_version += 1
            st.rerun()
    with col2:
        can_regen = (
            len(st.session_state.messages) >= 2
            and st.session_state.messages[-1]["role"] == "assistant"
        )
        regenerate_clicked = st.button(
            "RE-GEN",
            disabled=not can_regen,
            use_container_width=True,
        )

    md_export = format_chat_markdown(st.session_state.messages)
    st.download_button(
        "EXPORT LOG (.MD)",
        data=md_export,
        file_name="aldos_ai_cyberlog.md",
        mime="text/markdown",
        disabled=not bool(st.session_state.messages),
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
        <div class="cyber-subtitle">NEURAL INTERFACE v3.5 // ZERO-COST CLIENT-KEY ARCHITECTURE</div>
        {status_html}
    </div>
    """,
    unsafe_allow_html=True,
)

for msg in st.session_state.messages:
    avatar = "🦾" if msg["role"] == "user" else "⚡"
    with st.chat_message(msg["role"], avatar=avatar):
        for img in msg.get("images", []):
            st.image(img["bytes"], caption=img.get("name", "Immagine"), use_container_width=True)
        if msg.get("content"):
            st.markdown(msg["content"])

if regenerate_clicked:
    if not clean_key:
        st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")
    else:
        st.session_state.messages.pop()
        client = get_client(clean_key)
        contents = build_contents(st.session_state.messages, memory_turns)
        with st.chat_message("assistant", avatar="⚡"):
            try:
                reply = st.write_stream(
                    generate_stream(client, contents, system_instruction, temperature)
                )
                if not reply:
                    reply = "Nessun segnale testuale ricevuto dal nodo."
                    st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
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

prompt = st.chat_input("Trasmetti comando o allega un'immagine dalla sidebar...")

if prompt and not clean_key:
    st.warning("ACCESSO NEGATO: inserisci prima la tua Gemini API Key nella barra laterale.")

if prompt and clean_key:
    prepared_images = []
    for f in uploaded_files or []:
        mime = f.type or "image/png"
        prepared_images.append(
            {
                "name": f.name,
                "mime_type": mime,
                "bytes": f.getvalue(),
            }
        )

    user_msg = {
        "role": "user",
        "content": prompt,
        "images": prepared_images,
    }
    st.session_state.messages.append(user_msg)

    with st.chat_message("user", avatar="🦾"):
        for img in prepared_images:
            st.image(img["bytes"], caption=img["name"], use_container_width=True)
        st.markdown(prompt)

    client = get_client(clean_key)
    contents = build_contents(st.session_state.messages, memory_turns)

    with st.chat_message("assistant", avatar="⚡"):
        try:
            reply = st.write_stream(
                generate_stream(client, contents, system_instruction, temperature)
            )
            if not reply:
                reply = "Nessun segnale testuale ricevuto dal nodo."
                st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            if prepared_images:
                st.session_state.uploader_version += 1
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