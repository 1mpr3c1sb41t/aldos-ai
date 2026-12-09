import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="ALDO'S AI",
    page_icon="🤖",
    layout="centered",
)

st.title("ALDO'S AI")
st.caption(
    "Servizio gratuito con chiave personale: inserisci la tua Gemini API Key nella barra laterale. "
    "Nessun dato viene salvato sul server e nessun costo ricade sul gestore."
)

PRESETS = {
    "Assistente generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
    "Spiegazioni semplici": "Spiega ogni argomento in modo semplice, passo passo e con esempi concreti in italiano.",
    "Aiuto programmazione": "Sei un programmatore esperto. Fornisci codice pulito, commentato e spiegazioni essenziali in italiano.",
    "Analisi immagini e dettagli": "Analizza le immagini in modo accurato, ordinato e utile, segnalando dettagli rilevanti ed eventuali incertezze in italiano.",
    "Riassunti e testi": "Riassumi, riscrivi o migliora i testi mantenendo chiarezza, precisione e tono naturale in italiano.",
    "Personalizzato": "",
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
    lines = ["# Chat con ALDO'S AI\n"]
    for m in messages:
        autore = "Utente" if m["role"] == "user" else "ALDO'S AI"
        lines.append(f"### {autore}")
        if m.get("images"):
            nomi = ", ".join(img.get("name", "immagine") for img in m["images"])
            lines.append(f"*Immagini allegate: {nomi}*")
        lines.append(m.get("content", "") + "\n")
    return "\n".join(lines)


with st.sidebar:
    st.header("Accesso e impostazioni")
    st.info(
        "**Come funziona:**\n"
        "1. Crea una chiave gratuita su Google AI Studio (`aistudio.google.com`).\n"
        "2. Incollala qui sotto: ogni utente usa solo la propria chiave.\n"
        "3. Nota: ricerca web via API non attiva sul piano gratuito."
    )

    api_key = st.text_input(
        "La tua Gemini API Key",
        type="password",
        placeholder="Incolla qui la tua chiave...",
        help="Resta solo nella sessione del tuo browser.",
    )

    st.divider()
    preset_choice = st.selectbox("Modalità assistente", list(PRESETS.keys()))
    if preset_choice == "Personalizzato":
        system_instruction = st.text_area(
            "Istruzione di sistema personalizzata",
            value="Rispondi in modo chiaro, pratico e sintetico in italiano.",
        )
    else:
        system_instruction = PRESETS[preset_choice]
        st.caption(f"Stile attivo: *{system_instruction}*")

    temperature = st.slider(
        "Creatività risposte",
        min_value=0.0,
        max_value=1.5,
        value=0.7,
        step=0.1,
        help="Valori bassi = risposte più precise; valori alti = risposte più creative.",
    )

    memory_turns = st.slider(
        "Memoria conversazione (ultimi messaggi)",
        min_value=2,
        max_value=12,
        value=6,
        step=2,
        help="Meno messaggi = minor consumo della quota gratuita.",
    )

    st.divider()
    uploaded_files = st.file_uploader(
        "Allega immagini (opzionale)",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key=f"img_uploader_{st.session_state.uploader_version}",
        help="Carica una o più immagini da analizzare insieme al prossimo messaggio.",
    )
    if uploaded_files:
        st.caption(f"Immagini pronte: {len(uploaded_files)}")

    st.divider()
    total_chars = sum(len(m.get("content", "")) for m in st.session_state.messages)
    approx_tokens = total_chars // 4
    m1, m2 = st.columns(2)
    m1.metric("Messaggi", len(st.session_state.messages))
    m2.metric("Token stimati", f"~{approx_tokens}")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Pulisci chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.uploader_version += 1
            st.rerun()
    with col2:
        can_regen = (
            len(st.session_state.messages) >= 2
            and st.session_state.messages[-1]["role"] == "assistant"
        )
        regenerate_clicked = st.button(
            "Rigenera",
            disabled=not can_regen,
            use_container_width=True,
            help="Rigenera l'ultima risposta dell'assistente.",
        )

    md_export = format_chat_markdown(st.session_state.messages)
    st.download_button(
        "Scarica chat (.md)",
        data=md_export,
        file_name="aldos_ai_chat.md",
        mime="text/markdown",
        disabled=not bool(st.session_state.messages),
        use_container_width=True,
    )

clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        for img in msg.get("images", []):
            st.image(img["bytes"], caption=img.get("name", "Immagine"), use_container_width=True)
        if msg.get("content"):
            st.markdown(msg["content"])

if regenerate_clicked:
    if not clean_key:
        st.warning("Inserisci prima la tua Gemini API Key nella barra laterale a sinistra.")
    else:
        st.session_state.messages.pop()
        client = get_client(clean_key)
        contents = build_contents(st.session_state.messages, memory_turns)
        with st.chat_message("assistant"):
            try:
                reply = st.write_stream(
                    generate_stream(client, contents, system_instruction, temperature)
                )
                if not reply:
                    reply = "Nessuna risposta testuale ricevuta."
                    st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
                st.rerun()
            except Exception as e:
                error_text = str(e)
                if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                    st.error(
                        "Limite temporaneo di richieste raggiunto (errore 429) sulla chiave in uso. "
                        "Attendi circa 1 minuto e riprova con un solo messaggio."
                    )
                else:
                    st.error(f"Errore durante la chiamata API: {error_text}")

prompt = st.chat_input("Chiedimi qualsiasi cosa o chiedi qualcosa sulle immagini...")

if prompt and not clean_key:
    st.warning("Inserisci prima la tua Gemini API Key nella barra laterale a sinistra.")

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

    with st.chat_message("user"):
        for img in prepared_images:
            st.image(img["bytes"], caption=img["name"], use_container_width=True)
        st.markdown(prompt)

    client = get_client(clean_key)
    contents = build_contents(st.session_state.messages, memory_turns)

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(
                generate_stream(client, contents, system_instruction, temperature)
            )
            if not reply:
                reply = "Nessuna risposta testuale ricevuta."
                st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            if prepared_images:
                st.session_state.uploader_version += 1
                st.rerun()
        except Exception as e:
            error_text = str(e)
            if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                st.error(
                    "Limite temporaneo di richieste raggiunto (errore 429) sulla chiave in uso. "
                    "Attendi circa 1 minuto e riprova con un solo messaggio."
                )
            else:
                st.error(f"Errore durante la chiamata API: {error_text}")