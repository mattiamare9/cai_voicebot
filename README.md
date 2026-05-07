# CAI Voicebot – Comune di Codroipo

Voicebot prototype for municipal services. A citizen can ask questions about the Codroipo municipality and book appointments at its offices, using a Vapi voice agent backed by this FastAPI server.

---

## Architecture

```
src/cai_voicebot/
├── main.py                      # FastAPI app entry point; mounts all routers
├── routers/
│   └── vapi_tools.py            # POST /vapi/tools — the single webhook Vapi calls
├── services/
│   ├── rag_index.py             # TF-IDF index (TfidfVectorizer + cosine similarity)
│   ├── municipal_info.py        # Knowledge base chunks + search() via RagIndex
│   └── appointment_store.py     # In-memory appointment store (keyed by booking ID)
└── models/
    └── appointment.py           # Pydantic model: Appointment
```

### How it fits together

```
Citizen voice
     │
     ▼
  Vapi agent  ──── calls tools ────►  POST /vapi/tools  (routers/vapi_tools.py)
                                              │
                              ┌───────────────┼───────────────┐
                              ▼               ▼               ▼
                       get_municipal    list_offices    book_appointment
                          _info()                       check_appointment
                              │                               │
                   municipal_info.search()         appointment_store.py
                              │
                   rag_index.RagIndex
                   (TF-IDF + cosine sim)
                              │
                         CHUNKS list
                    (hardcoded knowledge base)
```

Vapi sends a `toolCallList` in the request body. `vapi_tools.py` parses each call, dispatches to the right service function, and returns `{ "results": [...] }`.

### RAG pipeline

`municipal_info.py` defines a list of self-contained text chunks (one per office + one for general info + one for appointments). At module load time, `RagIndex.fit(CHUNKS)` builds a TF-IDF matrix. At query time, `search(query)` transforms the query with the same vectorizer and returns the top-2 chunks by cosine similarity.

To migrate to a scraped knowledge base: replace `CHUNKS` with content loaded from `data/scraped_chunks.json` — the rest of the pipeline is unchanged. To upgrade to semantic search: replace `TfidfVectorizer` in `rag_index.py` with a `sentence-transformers` encoder.

### Tools exposed to Vapi

| Tool | Description |
|---|---|
| `get_municipal_info` | TF-IDF retrieval over Codroipo knowledge base |
| `list_offices` | Returns all offices and their services |
| `book_appointment` | Creates an appointment (in-memory); returns a booking ID |
| `check_appointment` | Looks up an appointment by booking ID |

---

## Setup

### Docker (recommended)

Requires Docker with the Compose plugin.

```bash
docker compose up --build
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:8501`

The frontend automatically points to the backend service inside the compose network. Stop everything with `Ctrl-C` or `docker compose down`.

### Local (no Docker)

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
# install backend dependencies
uv sync

# install frontend dependencies (first time only)
cd frontend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
```

---

## Run (local, no Docker)

Terminal 1 — backend:

```bash
uv run uvicorn cai_voicebot.main:app --reload
```

Terminal 2 — frontend:

```bash
cd frontend && .venv/bin/streamlit run app.py
```

The backend starts on `http://localhost:8000`, the frontend on `http://localhost:8501`.

To expose it to Vapi via ngrok:

```bash
ngrok http 8000
```

Use the resulting `https://<id>.ngrok-free.app` URL as the `serverUrl` in your Vapi tool configuration.

---

## Testing the endpoints manually

### Health check

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

### Test the RAG retrieval

The simplest way is via curl with natural-language queries (no exact keywords needed):

```bash
curl -s -X POST http://localhost:8000/vapi/tools \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [{
        "id": "c1",
        "type": "function",
        "function": {
          "name": "get_municipal_info",
          "arguments": "{\"query\": \"come faccio la carta d identita\"}"
        }
      }]
    }
  }'
# expect: Anagrafe chunk
```

Try these queries to verify each chunk is retrieved correctly:

| Query | Expected chunk |
|---|---|
| `"come faccio la carta d identita"` | Anagrafe e Stato Civile |
| `"devo pagare l IMU"` | Ufficio Tributi |
| `"voglio costruire un garage"` | Ufficio Tecnico Edilizia |
| `"aiuto per anziani non autosufficienti"` | Servizi Sociali |
| `"multa in zona ZTL"` | Polizia Locale |
| `"indirizzo del comune orari"` | chunk informazioni generali |

For a quicker multi-query test, run this Python snippet directly (no server needed):

```bash
uv run python - <<'EOF'
from cai_voicebot.services.municipal_info import search

queries = [
    ("come faccio la carta d identita", "Anagrafe"),
    ("devo pagare l IMU", "Tributi"),
    ("voglio costruire un garage", "Edilizia"),
    ("aiuto per anziani non autosufficienti", "Sociali"),
    ("multa in zona ZTL", "Polizia"),
    ("indirizzo del comune orari", "Codroipo"),
]

for q, expected_keyword in queries:
    result = search(q)
    hit = "✓" if expected_keyword.lower() in result.lower() else "✗"
    print(f"{hit} [{expected_keyword:10}] {q}")
EOF
```

### List all offices

```bash
curl -s -X POST http://localhost:8000/vapi/tools \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [{
        "id": "c2",
        "type": "function",
        "function": { "name": "list_offices", "arguments": "{}" }
      }]
    }
  }'
```

### Book an appointment

```bash
curl -s -X POST http://localhost:8000/vapi/tools \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [{
        "id": "c3",
        "type": "function",
        "function": {
          "name": "book_appointment",
          "arguments": "{\"office\": \"Anagrafe e Stato Civile\", \"citizen_name\": \"Mario Rossi\", \"date\": \"2026-05-15\", \"time\": \"10:00\"}"
        }
      }]
    }
  }'
# Returns a booking ID like: 3AD472A7
```

### Check an appointment

```bash
curl -s -X POST http://localhost:8000/vapi/tools \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [{
        "id": "c4",
        "type": "function",
        "function": {
          "name": "check_appointment",
          "arguments": "{\"booking_id\": \"3AD472A7\"}"
        }
      }]
    }
  }'
```

## Interactive API docs

FastAPI serves auto-generated docs at `http://localhost:8000/docs` — you can test all endpoints there without curl.

---

## What's next (planned steps)

- ~~**Step 3** – Small frontend to display booked appointments and conversation logs~~ ✅
- **Step 4** – PostgreSQL persistence for appointments
- ~~**Step 5** – Docker + docker-compose (backend + frontend)~~ ✅
- **Step 6** – Vapi agent configuration export and setup guide
- **Step 7** – JS-capable scraper (Playwright) to replace hardcoded chunks with live website content


