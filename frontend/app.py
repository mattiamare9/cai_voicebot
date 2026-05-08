import os
import time

import requests
import streamlit as st

st.set_page_config(
    page_title="Voicebot Demo – Comune di Codroipo",
    page_icon="🏛️",
    layout="wide",
)

# ── sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🏛️ Voicebot Demo")
    st.caption("Comune di Codroipo")
    st.divider()

    backend_url = st.text_input(
        "Backend URL",
        value=os.environ.get("BACKEND_URL", "http://localhost:8000"),
        label_visibility="collapsed",
        placeholder="http://localhost:8000",
    )

    try:
        r = requests.get(f"{backend_url}/health", timeout=2)
        if r.ok:
            st.success("Backend connesso", icon="✅")
        else:
            st.error("Backend in errore", icon="❌")
    except requests.exceptions.ConnectionError:
        st.error("Backend non raggiungibile", icon="❌")
    except requests.exceptions.Timeout:
        st.warning("Timeout connessione", icon="⚠️")

    st.divider()

    if st.button("🗑️ Wipe DB", use_container_width=True, type="primary"):
        requests.delete(f"{backend_url}/api/all", timeout=5)
        st.rerun()

    col_wa, col_wc = st.columns(2)
    if col_wa.button("🗑️ Wipe Appuntamenti", use_container_width=True):
        requests.delete(f"{backend_url}/api/appointments", timeout=5)
        st.rerun()
    if col_wc.button("🗑️ Wipe Conversazioni", use_container_width=True):
        requests.delete(f"{backend_url}/api/calls", timeout=5)
        st.rerun()

    st.divider()
    st.caption(
        "I dati si aggiornano ad ogni interazione con il voicebot Vapi."
    )

# ── tabs ───────────────────────────────────────────────────────────────────────
tab_appt, tab_calls = st.tabs(["📋 Appuntamenti", "💬 Conversazioni"])

# ── tab: appuntamenti ──────────────────────────────────────────────────────────
with tab_appt:
    col_ts, col_btn = st.columns([6, 1])
    col_ts.caption(f"Aggiornato: {time.strftime('%H:%M:%S')}")
    if col_btn.button("🔄", key="refresh_appt", help="Aggiorna"):
        st.rerun()

    try:
        resp = requests.get(f"{backend_url}/api/appointments", timeout=5)
        resp.raise_for_status()
        appointments = resp.json()
    except Exception as e:
        st.error(f"Impossibile caricare gli appuntamenti: {e}")
        appointments = []

    if not appointments:
        st.info(
            "Nessun appuntamento prenotato. Usa il voicebot per vederne qui.",
            icon="📭",
        )
    else:
        st.metric("Totale appuntamenti", len(appointments))
        st.divider()

        header = st.columns([1.2, 2.5, 2, 1.2, 1])
        for col, label in zip(
            header,
            ["**Codice**", "**Ufficio**", "**Cittadino**", "**Data**", "**Ora**"],
        ):
            col.markdown(label)
        st.divider()

        for appt in appointments:
            row = st.columns([1.2, 2.5, 2, 1.2, 1])
            row[0].code(appt["booking_id"], language=None)
            row[1].write(appt["office"])
            row[2].write(appt["citizen_name"])
            row[3].write(appt["date"])
            row[4].write(appt["time"])

# ── tab: conversazioni ─────────────────────────────────────────────────────────
with tab_calls:
    col_ts2, col_btn2 = st.columns([6, 1])
    col_ts2.caption(f"Aggiornato: {time.strftime('%H:%M:%S')}")
    if col_btn2.button("🔄", key="refresh_calls", help="Aggiorna"):
        st.rerun()

    try:
        resp = requests.get(f"{backend_url}/api/calls", timeout=5)
        resp.raise_for_status()
        calls = resp.json()
    except Exception as e:
        st.error(f"Impossibile caricare le conversazioni: {e}")
        calls = []

    if not calls:
        st.info(
            "Nessuna conversazione registrata. "
            "Le conversazioni vengono salvate automaticamente ad ogni tool call del voicebot.",
            icon="📭",
        )
    else:
        st.metric("Conversazioni", len(calls))
        st.divider()

        for call in calls:
            # filter to user/bot turns only
            msgs = [
                m for m in call.get("messages", [])
                if m.get("role") in ("user", "bot", "assistant")
            ]
            ts = (call.get("updated_at") or "")[:16].replace("T", " ")
            label = f"`{call['call_id'][:12]}…`  ·  {ts}  ·  {len(msgs)} messaggi"

            with st.expander(label):
                if not msgs:
                    st.caption("Nessun messaggio utente/assistente in questa sessione.")
                for m in msgs:
                    role = m.get("role", "")
                    text = m.get("message", "").strip()
                    if not text:
                        continue
                    if role == "user":
                        st.markdown(f"**👤 Cittadino:** {text}")
                    else:
                        st.markdown(f"**🤖 Assistente:** {text}")
