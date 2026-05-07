import os

import requests
import streamlit as st

# ── page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Comune di Codroipo – Voicebot Dashboard",
    page_icon="🏛️",
    layout="wide",
)

# ── sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🏛️ Voicebot Dashboard")
    st.caption("Comune di Codroipo")
    st.divider()

    backend_url = st.text_input(
        "Backend URL",
        value=os.environ.get("BACKEND_URL", "http://localhost:8000"),
        help="Indirizzo del server FastAPI",
    )

    # connection status
    try:
        resp = requests.get(f"{backend_url}/health", timeout=2)
        if resp.ok:
            st.success("Backend connesso", icon="✅")
        else:
            st.error("Backend risponde con errore", icon="❌")
    except requests.exceptions.ConnectionError:
        st.error("Backend non raggiungibile", icon="❌")
    except requests.exceptions.Timeout:
        st.warning("Backend lento (timeout)", icon="⚠️")

    st.divider()

    page = st.radio(
        "Navigazione",
        ["📋 Appuntamenti", "🔍 Test RAG", "💬 Conversation Logs"],
        label_visibility="collapsed",
    )

# ── helpers ────────────────────────────────────────────────────────────────────

def fetch_appointments() -> list[dict]:
    resp = requests.get(f"{backend_url}/api/appointments", timeout=5)
    resp.raise_for_status()
    return resp.json()


def query_rag(query: str) -> str:
    payload = {
        "message": {
            "type": "tool-calls",
            "toolCallList": [{
                "id": "ui-1",
                "type": "function",
                "function": {
                    "name": "get_municipal_info",
                    "arguments": f'{{"query": "{query}"}}',
                },
            }],
        }
    }
    resp = requests.post(f"{backend_url}/vapi/tools", json=payload, timeout=5)
    resp.raise_for_status()
    return resp.json()["results"][0]["result"]


# ── page: appuntamenti ─────────────────────────────────────────────────────────
if page == "📋 Appuntamenti":
    st.header("Appuntamenti prenotati")

    col_refresh, col_spacer = st.columns([1, 8])
    with col_refresh:
        refresh = st.button("🔄 Aggiorna")

    try:
        data = fetch_appointments()
    except Exception as e:
        st.error(f"Impossibile caricare gli appuntamenti: {e}")
        data = []

    if not data:
        st.info("Nessun appuntamento prenotato ancora. Prova a prenotarne uno via API o tramite il voicebot.")
    else:
        st.metric("Appuntamenti attivi", len(data))
        st.divider()

        # one card per appointment
        for appt in data:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([1.2, 2, 2, 1.5])
                c1.markdown(f"**`{appt['booking_id']}`**")
                c2.markdown(f"🏢 {appt['office']}")
                c3.markdown(f"👤 {appt['citizen_name']}")
                c4.markdown(f"📅 {appt['date']} · {appt['time']}")


# ── page: test rag ─────────────────────────────────────────────────────────────
elif page == "🔍 Test RAG":
    st.header("Test retrieval RAG")
    st.caption(
        "Inserisci una domanda in linguaggio naturale. "
        "Il backend esegue TF-IDF sui chunk della knowledge base e restituisce i più rilevanti."
    )

    with st.form("rag_form"):
        query = st.text_input(
            "Domanda",
            placeholder="es. devo rinnovare la carta d'identità, dove vado?",
        )
        submitted = st.form_submit_button("Cerca", type="primary")

    if submitted and query.strip():
        with st.spinner("Interrogo il backend..."):
            try:
                result = query_rag(query.strip())
                st.success("Risultato restituito al voicebot:")
                st.markdown(result)
            except Exception as e:
                st.error(f"Errore: {e}")
    elif submitted:
        st.warning("Inserisci una domanda prima di cercare.")

    with st.expander("Query di esempio"):
        examples = [
            "devo rinnovare la carta d'identità, dove vado?",
            "ho ricevuto un avviso IMU, a chi mi rivolgo?",
            "voglio fare un ampliamento della casa",
            "mia nonna è anziana e ha bisogno di assistenza",
            "ho preso una multa in ZTL",
            "qual è l'indirizzo del municipio?",
        ]
        for ex in examples:
            st.markdown(f"- _{ex}_")


# ── page: conversation logs ────────────────────────────────────────────────────
elif page == "💬 Conversation Logs":
    st.header("Conversation Logs")

    st.info(
        "**Funzionalità in arrivo.**\n\n"
        "I log delle conversazioni saranno disponibili una volta configurato "
        "il webhook Vapi per registrare le trascrizioni. "
        "Ogni sessione vocale verrà salvata con timestamp, trascrizione e strumenti chiamati.",
        icon="🚧",
    )

    with st.expander("Come funzionerà"):
        st.markdown("""
Vapi espone un evento `end-of-call-report` che include la trascrizione completa della chiamata.
Basterà:

1. Aggiungere un endpoint `POST /vapi/webhook` al backend
2. Salvare il payload su database (o in memoria per il prototipo)
3. Visualizzare qui la lista delle sessioni con filtro per data e trascrizione espandibile
        """)
