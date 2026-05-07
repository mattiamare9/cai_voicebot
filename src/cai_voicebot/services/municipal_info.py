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

_GENERAL_INFO = {
    "indirizzo": "Piazza Libertà, 28 – 33033 Codroipo (UD)",
    "centralino": "0432 905111",
    "email": "comune@comune.codroipo.ud.it",
    "pec": "comune.codroipo@certgov.fvg.it",
    "sito": "https://www.comune.codroipo.ud.it",
    "orari_generali": "Lunedì–Venerdì: 09:00–12:30 | Martedì e Giovedì pomeriggio: 15:00–17:00",
}

_KEYWORDS: dict[str, str] = {
    "carta d'identità": "anagrafe",
    "carta identita": "anagrafe",
    "residenza": "anagrafe",
    "certificat": "anagrafe",
    "nascita": "anagrafe",
    "matrimonio": "anagrafe",
    "stato civile": "anagrafe",
    "imu": "tributi",
    "tari": "tributi",
    "tribut": "tributi",
    "irpef": "tributi",
    "imposta": "tributi",
    "edilizia": "edilizia",
    "costruire": "edilizia",
    "scia": "edilizia",
    "agibilità": "edilizia",
    "catastale": "edilizia",
    "permesso di costruire": "edilizia",
    "social": "sociali",
    "maternità": "sociali",
    "anzian": "sociali",
    "disabil": "sociali",
    "contribut": "sociali",
    "bonus": "sociali",
    "polizia": "polizia",
    "ztl": "polizia",
    "contrassegno": "polizia",
    "sinistro": "polizia",
    "suolo pubblico": "polizia",
    "indirizzo": "generale",
    "telefono": "generale",
    "email": "generale",
    "contatt": "generale",
    "orari": "generale",
    "sede": "generale",
    "dove": "generale",
}

_OFFICE_MAP = {
    "anagrafe": 0,
    "tributi": 1,
    "edilizia": 2,
    "sociali": 3,
    "polizia": 4,
}


def _format_office(office: dict) -> str:
    services = ", ".join(office["services"])
    return (
        f"Ufficio: {office['name']}\n"
        f"Servizi: {services}\n"
        f"Orari: {office['hours']}\n"
        f"Telefono: {office['phone']}"
    )


def _general_info() -> str:
    return (
        f"Comune di Codroipo\n"
        f"Indirizzo: {_GENERAL_INFO['indirizzo']}\n"
        f"Centralino: {_GENERAL_INFO['centralino']}\n"
        f"Email: {_GENERAL_INFO['email']}\n"
        f"PEC: {_GENERAL_INFO['pec']}\n"
        f"Orari generali: {_GENERAL_INFO['orari_generali']}"
    )


def _normalize(text: str) -> str:
    replacements = {"à": "a", "è": "e", "é": "e", "ì": "i", "ò": "o", "ù": "u", "'": " ", "'": " "}
    t = text.lower()
    for src, dst in replacements.items():
        t = t.replace(src, dst)
    return t


def search(query: str) -> str:
    q = _normalize(query)
    matched_category: str | None = None
    for keyword, category in _KEYWORDS.items():
        if _normalize(keyword) in q:
            matched_category = category
            break

    if matched_category == "generale" or matched_category is None:
        if any(_normalize(k) in q for k in ("indirizzo", "dove", "sede", "telefono", "contatt", "email", "orari")):
            return _general_info()
        # no specific match: return general info + office names
        office_names = "\n".join(f"- {o['name']}" for o in OFFICES)
        return (
            f"{_general_info()}\n\n"
            f"Uffici disponibili:\n{office_names}\n\n"
            "Puoi chiedermi informazioni su un ufficio specifico o su un servizio in particolare."
        )

    idx = _OFFICE_MAP.get(matched_category)
    if idx is not None:
        return _format_office(OFFICES[idx])

    return _general_info()


def list_offices() -> str:
    lines = []
    for office in OFFICES:
        services = ", ".join(office["services"])
        lines.append(f"• {office['name']}: {services}")
    return "Uffici del Comune di Codroipo:\n" + "\n".join(lines)
