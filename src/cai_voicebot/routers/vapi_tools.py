import json
from typing import Any

from fastapi import APIRouter, HTTPException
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
    message = request.message
    tool_call_list = message.get("toolCallList", [])

    if not tool_call_list:
        raise HTTPException(status_code=400, detail="toolCallList vuota o assente")

    results = []
    for tool_call in tool_call_list:
        call_id = tool_call.get("id", "")
        name = tool_call.get("function", {}).get("name", "")
        args = _parse_args(tool_call)
        result = _dispatch(name, args)
        results.append({"toolCallId": call_id, "result": result})

    return {"results": results}
