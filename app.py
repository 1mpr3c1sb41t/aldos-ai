import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="ALDO'S AI", page_icon="🤖", layout="centered")
st.title("ALDO'S AI")
st.caption(
    "Servizio gratuito con chiave personale: inserisci la tua Gemini API Key nella barra laterale. "
    "Nessun dato viene salvato sul server e nessun costo ricade sul gestore."
)

PRESETS = {
    "Assistente generale": "Rispondi in modo chiaro, pratico e sintetico in italiano.",
    "Spiegazioni semplici": "Spiega ogni argomento in modo semplice, passo passo e con esempi concreti in italiano.",
    "Aiuto programmazione": "Sei un programmatore esperto. Fornisci codice pulito, commentato e spiegazioni essenziali in italiano.",
    "Riassunti e testi": "Riassumi, riscrivi o migliora i testi mantenendo chiarezza, precisione e tono naturale in italiano.",
    "Personalizzato": "",
}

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
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Pulisci chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    with col2:
        chat_export = "\n\n".join(
            f"{'UTENTE' if m['role'] == 'user' else 'ALDO’S AI'}: {m['content']}"
            for m in st.session_state.get("messages", [])
        )
        st.download_button(
            "Scarica chat",
            data=chat_export or "Nessun messaggio presente.",
            file_name="aldos_ai_chat.txt",
            mime="text/plain",
            disabled=not bool(st.session_state.get("messages")),
            use_container_width=True,
        )

if "messages" not in st.session_state:
    st.session_state.messages = []

if "active_key" not in st.session_state:
    st.session_state.active_key = ""


@st.cache_resource
def get_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


clean_key = api_key.strip()
if clean_key != st.session_state.active_key:
    get_client.clear()
    st.session_state.active_key = clean_key

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Chiedimi qualsiasi cosa...")

if prompt and not clean_key:
    st.warning("Inserisci prima la tua Gemini API Key nella barra laterale a sinistra.")

if prompt and clean_key:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    client = get_client(clean_key)

    recent_messages = st.session_state.messages[-memory_turns:]
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in recent_messages
    ]

    def stream_response():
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

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(stream_response())
            if not reply:
                reply = "Nessuna risposta testuale ricevuta."
                st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            error_text = str(e)
            if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                st.error(
                    "Limite temporaneo di richieste raggiunto (errore 429) sulla chiave in uso. "
                    "Attendi circa 1 minuto e riprova con un solo messaggio."
                )
            else:
                st.error(f"Errore durante la chiamata API: {error_text}")