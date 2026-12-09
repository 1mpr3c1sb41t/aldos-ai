import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="ALDO'S AI", page_icon="🤖")
st.title("ALDO'S AI")
st.caption(
    "Servizio gratuito con chiave personale: inserisci la tua Gemini API Key nella barra laterale "
    "prima di scrivere. Nessun addebito sul gestore dell'app."
)

with st.sidebar:
    st.header("Accesso e impostazioni")
    st.info(
        "**Come funziona:**\n"
        "1. Ottieni una chiave API gratuita su Google AI Studio (`aistudio.google.com`).\n"
        "2. Incollala qui sotto: ogni utente usa solo la propria chiave.\n"
        "3. Nota: il modello gira senza ricerca web attiva via API e risponde solo all'ultimo messaggio."
    )
    api_key = st.text_input(
        "La tua Gemini API Key",
        type="password",
        placeholder="Incolla qui la tua chiave...",
        help="Non viene salvata sul server: resta nella tua sessione del browser.",
    )
    system_instruction = st.text_area(
        "Istruzione di sistema (ruolo / stile)",
        value="Rispondi in modo chiaro, pratico e sintetico in italiano.",
    )
    if st.button("Pulisci chat"):
        st.session_state.messages = []
        st.rerun()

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
        st.write(msg["content"])

prompt = st.chat_input("Chiedimi qualsiasi cosa...")

if prompt and not clean_key:
    st.warning(
        "Devi inserire la tua Gemini API Key nella barra laterale a sinistra prima di inviare un messaggio."
    )

if prompt and clean_key:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    client = get_client(clean_key)

    with st.chat_message("assistant"):
        with st.spinner("Sto pensando..."):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                    ),
                )
                reply = response.text or "Nessuna risposta testuale ricevuta."
                st.write(reply)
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