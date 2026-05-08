# CAI Voicebot – Comune di Codroipo

A voice assistant prototype for municipal services. Citizens can ask questions about the Comune di Codroipo and book appointments at its offices through a Vapi voice agent backed by a FastAPI server.

---

## Architecture

```
Citizen voice / chat
        │
        ▼
   Vapi agent
        │  tool calls
        ▼
POST /vapi/tools          ← routers/vapi_tools.py
        │
        ├── get_municipal_info  → services/municipal_info.py → RagIndex (TF-IDF)
        ├── list_offices        → services/municipal_info.py
        ├── book_appointment    → services/appointment_store.py → PostgreSQL
        └── check_appointment   → services/appointment_store.py → PostgreSQL

POST /vapi/webhook        ← routers/vapi_tools.py
        │ conversation-update / end-of-call-report
        └── services/appointment_store.py → call_logs table

GET  /api/appointments    ← routers/appointments.py
GET  /api/calls           ← routers/appointments.py
```

```
src/cai_voicebot/
├── main.py
├── routers/
│   ├── vapi_tools.py        # /vapi/tools + /vapi/webhook
│   └── appointments.py      # /api/appointments, /api/calls, DELETE endpoints
├── services/
│   ├── rag_index.py         # TfidfVectorizer + cosine similarity
│   ├── municipal_info.py    # knowledge base chunks + search()
│   └── appointment_store.py # PostgreSQL CRUD for appointments and call logs
└── models/
    └── appointment.py
```

### Services

**`vapi_tools.py`** — the main Vapi integration point. Receives `toolCallList`, dispatches each call to the appropriate service function, returns `{"results": [...]}`. Also handles server lifecycle events (`conversation-update`, `end-of-call-report`) on `/vapi/webhook` to persist conversation transcripts.

**`municipal_info.py`** — hardcoded knowledge base of 7 self-contained text chunks (one per office + general info + appointment info). At module load, `RagIndex.fit(CHUNKS)` builds a TF-IDF matrix. Queries use the same vectorizer and return top-2 chunks by cosine similarity.

**`appointment_store.py`** — PostgreSQL-backed store for appointments and call logs. Tables are created automatically on first connection. Call log upserts use a prefix-matching strategy to aggregate multiple tool calls from the same conversation into a single row (see *Limitations* below).

---

## Vapi agent configuration

### Tools

Four tools are configured on the assistant, each pointing to `https://<ngrok-url>/vapi/tools` as the server URL:

| Tool | Arguments | Description |
|---|---|---|
| `get_municipal_info` | `query: string` | TF-IDF retrieval over the knowledge base |
| `list_offices` | — | Returns all offices with services and hours |
| `book_appointment` | `office`, `citizen_name`, `date`, `time` | Creates an appointment, returns a booking ID |
| `check_appointment` | `booking_id` | Looks up an appointment by ID |

### System prompt

```
Sei un assistente vocale del Comune di Codroipo.

Parli sempre in italiano, con tono chiaro, cortese e istituzionale.

Aiuti i cittadini a:
- ottenere informazioni sui servizi comunali;
- simulare la prenotazione di appuntamenti presso uffici comunali.

Usa i tool disponibili quando servono informazioni o azioni.

Se il cittadino chiede quali uffici sono disponibili, usa list_offices.
Se chiede informazioni su servizi comunali, usa get_municipal_info.
Se vuole prenotare, raccogli ufficio, nome e cognome, data e ora; poi usa book_appointment.
Se fornisce un codice prenotazione, usa check_appointment.

Dai risposte brevi, adatte a una conversazione telefonica.
Non inventare informazioni.
```

### Server URL (lifecycle events)

In the assistant settings, set **Server URL** to `https://<ngrok-url>/vapi/webhook`. This receives `conversation-update` and `end-of-call-report` events used to persist conversation transcripts.

### Recreating the assistant

A sanitized export is provided in [`vapi_assistant.json`](vapi_assistant.json). The steps to import it:

1. In [Vapi dashboard](https://dashboard.vapi.ai), create a new assistant and paste the JSON (excluding the `_note` field)
2. Replace `YOUR_NGROK_URL` in the server URL with your active ngrok URL
3. Create the four tools manually with the argument schemas below, setting server URL = `https://YOUR_NGROK_URL/vapi/tools`, then attach them to the assistant

`toolIds` are not included in the export as they are account-specific. The tools must be recreated with these schemas:

<details>
<summary>Tool schemas</summary>

**`get_municipal_info`**
```json
{ "name": "get_municipal_info", "parameters": { "type": "object", "properties": { "query": { "type": "string", "description": "Domanda in linguaggio naturale sul comune o sui suoi servizi" } }, "required": ["query"] } }
```

**`list_offices`**
```json
{ "name": "list_offices", "parameters": { "type": "object", "properties": {} } }
```

**`book_appointment`**
```json
{ "name": "book_appointment", "parameters": { "type": "object", "properties": { "office": { "type": "string" }, "citizen_name": { "type": "string" }, "date": { "type": "string", "description": "YYYY-MM-DD" }, "time": { "type": "string", "description": "HH:MM" } }, "required": ["office", "citizen_name", "date", "time"] } }
```

**`check_appointment`**
```json
{ "name": "check_appointment", "parameters": { "type": "object", "properties": { "booking_id": { "type": "string" } }, "required": ["booking_id"] } }
```
</details>

---

## Setup

### Docker (recommended)

```bash
# Prima volta o dopo aver cambiato dipendenze
docker compose up --build

# Avvii successivi (il codice si ricarica automaticamente)
docker compose up
```

| Service | URL |
|---|---|
| Backend | http://localhost:8000 |
| Frontend | http://localhost:8501 |
| Adminer (DB) | http://localhost:8080 |

### Expose to Vapi via ngrok

```bash
ngrok http 8000
```

Use the resulting `https://<id>.ngrok-free.app` URL in all Vapi tool and server URL configurations.

---

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/vapi/tools` | Vapi tool call webhook |
| `POST` | `/vapi/webhook` | Vapi lifecycle events |
| `GET` | `/api/appointments` | List all appointments |
| `GET` | `/api/calls` | List conversation logs |
| `DELETE` | `/api/appointments` | Wipe appointments |
| `DELETE` | `/api/calls` | Wipe conversation logs |
| `DELETE` | `/api/all` | Wipe everything |


---

## Design choices

**TF-IDF over semantic search.** For a small, domain-specific knowledge base (7 chunks), TF-IDF with bigrams is fast, interpretable, and requires no external embedding API. The `RagIndex` class wraps `TfidfVectorizer` + cosine similarity behind a single `search(query)` interface; swapping in `sentence-transformers` later requires changing only that class.

**One webhook endpoint for all tool calls.** Vapi sends a `toolCallList` even when a single tool is invoked. Handling it as a list means the backend is ready for parallel tool calls without any code change.

**Argument parsing with fallback.** `_parse_args()` handles `function.arguments` as both a JSON string (the common Vapi format) and a plain dict, with a final fallback to `function.parameters`. This avoids brittle failures when different Vapi model providers serialize arguments differently.

**PostgreSQL from the start.** Using Postgres makes the demo reproducible across rebuilds and reflects a realistic architecture.

**Explicit tool guidance in the system prompt.** Rather than letting the model decide when to use tools, the prompt names each tool and the exact trigger condition (`"se il cittadino chiede quali uffici sono disponibili, usa list_offices"`). This avoids hedging responses like "I can't check that" when the tool is available.


---

## Limitations
**NO Conversation log aggregation.** In Vapi's chat playground, `chat.id` changes on every tool call rather than being stable for the whole session. 

**Knowledge base is hardcoded.** The 7 chunks were written manually. A Playwright scraper would replace them with live content from the Comune di Codroipo website; the `RagIndex` interface is unchanged.

**Final assistant message not captured in chat mode.** `artifact.messages` in a tool call payload contains the conversation up to the user's last message — the assistant's response is generated *after* the tool result is returned and is therefore not in any tool call payload. The `/vapi/webhook` endpoint captures this via `conversation-update` for real voice calls, but Vapi's chat playground does not send those events to the server URL.

**No authentication.** The DELETE endpoints (`/api/appointments`, `/api/calls`) are unauthenticated. Acceptable for a demo behind ngrok; not for production.

**Single-node, no connection pooling.** Each request to `appointment_store` opens a new psycopg2 connection. Replacing `_conn()` with a `psycopg2.pool.ThreadedConnectionPool` would be the first scalability fix.

---

## What I would improve with more time

- **Playwright scraper** to build the knowledge base from the live municipal website, replacing hardcoded chunks
- **Semantic search** via `sentence-transformers` for better Italian-language retrieval
- **Connection pooling** in the appointment store
- **API key authentication** on admin endpoints
- **Structured conversation storage** — currently messages are stored as a JSON blob; normalising them into a `messages` table would enable filtering, analytics, and better UI queries

---

## AI tools used

**Claude (claude-sonnet-4-6, via Claude Code)** — used throughout the project for:
- scaffolding the FastAPI + Docker Compose structure
- writing and iterating on the Vapi integration code (`vapi_tools.py`, argument parsing, response format)
- designing and implementing the conversation log feature (PostgreSQL schema, upsert logic, prefix-matching aggregation strategy)
- frontend development (Streamlit layout, tab structure, wipe controls)
- debugging payload structure by analysing backend logs


All generated code was reviewed, tested against live Vapi calls, and adjusted based on observed behaviour.
