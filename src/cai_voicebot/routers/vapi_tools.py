import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from cai_voicebot.services import appointment_store, municipal_info

router = APIRouter(prefix="/vapi", tags=["vapi"])


class VapiToolsRequest(BaseModel):
    message: dict[str, Any]


def _parse_args(tool_call: dict[str, Any]) -> dict[str, Any]:
    fn = tool_call.get("function", {})
    raw = fn.get("arguments")
    if isinstance(raw, str):
        return json.loads(raw) if raw else {}
    if isinstance(raw, dict):
        return raw
    params = tool_call.get("parameters")
    if isinstance(params, dict):
        return params
    return {}


def _dispatch(name: str, args: dict[str, Any]) -> str:
    if name == "get_municipal_info":
        query = args.get("query", "")
        if not query:
            return "Per favore fornisci una domanda o un argomento da ricercare."
        return municipal_info.search(query)

    if name == "list_offices":
        return municipal_info.list_offices()

    if name == "book_appointment":
        office = args.get("office", "").strip()
        citizen_name = args.get("citizen_name", "").strip()
        date = args.get("date", "").strip()
        time = args.get("time", "").strip()
        if not all([office, citizen_name, date, time]):
            return "Dati mancanti. Fornisci: ufficio, nome del cittadino, data e ora."
        appt = appointment_store.book(office, citizen_name, date, time)
        return (
            f"Appuntamento prenotato con successo!\n"
            f"ID prenotazione: {appt.booking_id}\n"
            f"Ufficio: {appt.office}\n"
            f"Nome: {appt.citizen_name}\n"
            f"Data: {appt.date} alle {appt.time}"
        )

    if name == "check_appointment":
        booking_id = args.get("booking_id", "").strip()
        if not booking_id:
            return "Fornisci l'ID della prenotazione."
        appt = appointment_store.get(booking_id)
        if appt is None:
            return f"Nessuna prenotazione trovata con ID {booking_id}."
        return (
            f"Prenotazione {appt.booking_id}\n"
            f"Ufficio: {appt.office}\n"
            f"Nome: {appt.citizen_name}\n"
            f"Data: {appt.date} alle {appt.time}"
        )

    return f"Strumento sconosciuto: {name}"


@router.post("/tools")
async def handle_tool_calls(request: VapiToolsRequest) -> dict[str, Any]:
    #print("VAPI TOOL REQUEST:", request.model_dump(), flush=True)

    message = request.message
    tool_call_list = message.get("toolCallList", [])
    print("VAPI TOOL CALL LIST:", tool_call_list, flush=True)

    if not tool_call_list:
        raise HTTPException(status_code=400, detail="toolCallList vuota o assente")

    results = []
    for tool_call in tool_call_list:
        # print("TOOL CALL:", tool_call, flush=True)

        call_id = tool_call.get("id", "")
        name = tool_call.get("function", {}).get("name", "")
        args = _parse_args(tool_call)
        print(f"VAPI TOOL: {name} | ARGS: {args}", flush=True)

        result = _dispatch(name, args)
        results.append({"toolCallId": call_id, "result": result})

    print("VAPI TOOL RESPONSE:", results, flush=True)

    # debug: dump top-level keys and ID fields to find the stable session ID
    call = message.get("call", {})
    chat = message.get("chat", {})
    artifact = message.get("artifact", {})
    print(
        "SESSION DEBUG | top-level keys:", list(message.keys()),
        "| call.id:", call.get("id"),
        "| chat.id:", chat.get("id"),
        "| artifact.chat.id:", artifact.get("chat", {}).get("id"),
        "| artifact keys:", list(artifact.keys()),
        flush=True,
    )

    session_id = (
        call.get("id")
        or chat.get("id")
        or artifact.get("chat", {}).get("id")
    )
    artifact_messages = artifact.get("messages", [])
    if session_id and artifact_messages:
        try:
            appointment_store.upsert_call_log(session_id, artifact_messages)
        except Exception as exc:
            print(f"call_log upsert failed: {exc}", flush=True)

    return {"results": results}


@router.post("/webhook")
async def handle_vapi_webhook(request: Request) -> dict[str, Any]:
    body = await request.json()
    print("VAPI WEBHOOK RAW:", json.dumps(body, ensure_ascii=False)[:1000], flush=True)

    # Vapi wraps all server events in {"message": {...}}
    message = body.get("message", body)
    msg_type = message.get("type")
    print(f"VAPI WEBHOOK TYPE: {msg_type}", flush=True)

    if msg_type in ("conversation-update", "end-of-call-report"):
        call = message.get("call", {})
        chat = message.get("chat", {})
        session_id = (
            call.get("id")
            or chat.get("id")
            or message.get("artifact", {}).get("chat", {}).get("id")
        )
        messages = (
            message.get("messages")
            or message.get("artifact", {}).get("messages", [])
        )
        print(f"VAPI WEBHOOK session_id: {session_id} | messages count: {len(messages) if messages else 0}", flush=True)
        if session_id and messages:
            try:
                appointment_store.upsert_call_log(session_id, messages)
            except Exception as exc:
                print(f"call_log upsert failed: {exc}", flush=True)

    return {"ok": True}
