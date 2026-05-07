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
│   ├── municipal_info.py        # Hardcoded Codroipo office/service data + keyword search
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
                      municipal_info.py             appointment_store.py
```

Vapi sends a `toolCallList` in the request body. `vapi_tools.py` parses each call, dispatches to the right service function, and returns `{ "results": [...] }`.

### Tools exposed to Vapi

| Tool | Description |
|---|---|
| `get_municipal_info` | Keyword search over hardcoded Codroipo office/service data |
| `list_offices` | Returns all offices and their services |
| `book_appointment` | Creates an appointment (in-memory); returns a booking ID |
| `check_appointment` | Looks up an appointment by booking ID |

---

## Setup

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
# install dependencies (first time only)
uv sync
```

---

## Run

```bash
uv run uvicorn cai_voicebot.main:app --reload
```

The server starts on `http://localhost:8000`.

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

### Ask about a municipal service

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
          "arguments": "{\"query\": \"carta d identita\"}"
        }
      }]
    }
  }'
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

---

## Interactive API docs

FastAPI serves auto-generated docs at `http://localhost:8000/docs` — you can test all endpoints there without curl.

---

## What's next (planned steps)

- **Step 2** – Web scraping of `comune.codroipo.ud.it` + sentence-transformers embeddings + FAISS similarity search (replaces hardcoded keyword matching)
- **Step 3** – Small frontend to display booked appointments and conversation logs
- **Step 4** – PostgreSQL persistence for appointments
- **Step 5** – Docker + docker-compose (backend, db, frontend)
- **Step 6** – Vapi agent configuration export and setup guide
