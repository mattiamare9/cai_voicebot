from cai_voicebot.services.rag_index import RagIndex

OFFICES = [
    {
        "name": "Anagrafe e Stato Civile",
        "services": [
            "Carta d'identità",
            "Certificati anagrafici",
            "Cambio residenza",
            "Dichiarazione di nascita",
            "Matrimonio civile",
        ],
        "hours": "Lunedì, Mercoledì, Venerdì: 09:00–12:30 | Martedì, Giovedì: 09:00–12:30 e 15:00–17:00",
        "phone": "0432 905111",
    },
    {
        "name": "Ufficio Tributi",
        "services": [
            "IMU",
            "TARI",
            "Addizionale IRPEF comunale",
            "Accertamenti tributari",
        ],
        "hours": "Martedì e Giovedì: 09:00–12:00 e 15:00–17:00",
        "phone": "0432 905111",
    },
    {
        "name": "Ufficio Tecnico – Edilizia Privata",
        "services": [
            "Permesso di costruire",
            "SCIA edilizia",
            "Agibilità",
            "Visure catastali",
        ],
        "hours": "Lunedì e Mercoledì: 10:00–12:00 | Giovedì: 15:00–17:00",
        "phone": "0432 905111",
    },
    {
        "name": "Servizi Sociali",
        "services": [
            "Assegno di maternità",
            "Bonus sociale energia",
            "Supporto anziani e disabili",
            "Contributi economici straordinari",
        ],
        "hours": "Lunedì: 09:00–12:00 | Mercoledì: 15:00–17:00",
        "phone": "0432 905111",
    },
    {
        "name": "Polizia Locale",
        "services": [
            "Permessi ZTL",
            "Contrassegni disabili",
            "Denunce sinistri stradali",
            "Autorizzazioni occupazione suolo pubblico",
        ],
        "hours": "Lunedì–Venerdì: 08:00–13:00",
        "phone": "0432 905111",
    },
]

# ---------------------------------------------------------------------------
# Knowledge base: flat text chunks fed into the TF-IDF index.
# Each chunk is self-contained so the retrieved text can be passed directly
# to the Vapi agent as context.
#
# To migrate to a scraped knowledge base:
#   1. Run a Playwright scraper over comune.codroipo.ud.it
#   2. Split the extracted text into ~300-token chunks
#   3. Save to data/scraped_chunks.json
#   4. Replace CHUNKS with: json.loads(Path("data/scraped_chunks.json").read_text())
#   The RagIndex.fit() call below requires no other change.
# ---------------------------------------------------------------------------

CHUNKS: list[str] = [
    # --- General info ---
    (
        "Comune di Codroipo. "
        "Indirizzo: Piazza Libertà 28, 33033 Codroipo (UD). "
        "Centralino: 0432 905111. "
        "Email: comune@comune.codroipo.ud.it. "
        "PEC: comune.codroipo@certgov.fvg.it. "
        "Sito: www.comune.codroipo.ud.it. "
        "Orari generali: lunedì–venerdì 09:00–12:30; martedì e giovedì anche 15:00–17:00."
    ),
    # --- Anagrafe ---
    (
        "Ufficio Anagrafe e Stato Civile del Comune di Codroipo. "
        "Servizi: carta d'identità, certificati anagrafici, cambio di residenza, "
        "dichiarazione di nascita, matrimonio civile, stato di famiglia, estratto di nascita. "
        "Orari: lunedì, mercoledì, venerdì 09:00–12:30; martedì e giovedì 09:00–12:30 e 15:00–17:00. "
        "Telefono: 0432 905111."
    ),
    # --- Tributi ---
    (
        "Ufficio Tributi del Comune di Codroipo. "
        "Servizi: IMU (imposta municipale propria), TARI (tassa rifiuti), "
        "addizionale IRPEF comunale, accertamenti tributari, rimborsi fiscali. "
        "Orari: martedì e giovedì 09:00–12:00 e 15:00–17:00. "
        "Telefono: 0432 905111."
    ),
    # --- Edilizia ---
    (
        "Ufficio Tecnico – Edilizia Privata del Comune di Codroipo. "
        "Servizi: permesso di costruire, SCIA edilizia, certificato di agibilità, "
        "visure catastali, condono edilizio, pratiche urbanistiche. "
        "Orari: lunedì e mercoledì 10:00–12:00; giovedì 15:00–17:00. "
        "Telefono: 0432 905111."
    ),
    # --- Servizi Sociali ---
    (
        "Servizi Sociali del Comune di Codroipo. "
        "Servizi: assegno di maternità, bonus sociale energia, supporto ad anziani e disabili, "
        "contributi economici straordinari, assistenza domiciliare, servizi per minori. "
        "Orari: lunedì 09:00–12:00; mercoledì 15:00–17:00. "
        "Telefono: 0432 905111."
    ),
    # --- Polizia Locale ---
    (
        "Polizia Locale del Comune di Codroipo. "
        "Servizi: permessi ZTL, contrassegni per disabili, denunce sinistri stradali, "
        "autorizzazioni per occupazione di suolo pubblico, controllo del territorio. "
        "Orari: lunedì–venerdì 08:00–13:00. "
        "Telefono: 0432 905111."
    ),
    # --- Prenotazione appuntamenti ---
    (
        "Prenotazione appuntamenti al Comune di Codroipo. "
        "È possibile prenotare un appuntamento presso gli uffici comunali: "
        "Anagrafe e Stato Civile, Ufficio Tributi, Ufficio Tecnico Edilizia Privata, "
        "Servizi Sociali, Polizia Locale. "
        "Per prenotare indicare: ufficio desiderato, nome e cognome, data e ora preferita."
    ),
]

_index = RagIndex()
_index.fit(CHUNKS)


def search(query: str, top_k: int = 2) -> str:
    results = _index.search(query, top_k=top_k)
    if not results:
        return (
            "Non ho trovato informazioni specifiche. "
            "Contatta il Comune di Codroipo al numero 0432 905111 "
            "o via email a comune@comune.codroipo.ud.it."
        )
    return "\n\n".join(results)


def list_offices() -> str:
    lines = []
    for office in OFFICES:
        services = ", ".join(office["services"])
        lines.append(f"• {office['name']}: {services}")
    return "Uffici del Comune di Codroipo:\n" + "\n".join(lines)
