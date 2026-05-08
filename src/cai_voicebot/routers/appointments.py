from fastapi import APIRouter
from cai_voicebot.services import appointment_store

router = APIRouter(prefix="/api", tags=["appointments"])


@router.get("/appointments")
async def list_appointments() -> list[dict]:
    return [a.model_dump() for a in appointment_store.all_appointments()]


@router.get("/calls")
async def list_calls() -> list[dict]:
    return appointment_store.list_call_logs()


@router.delete("/appointments")
async def delete_appointments() -> dict:
    appointment_store.wipe_appointments()
    return {"ok": True}


@router.delete("/calls")
async def delete_calls() -> dict:
    appointment_store.wipe_call_logs()
    return {"ok": True}


@router.delete("/all")
async def delete_all() -> dict:
    appointment_store.wipe_appointments()
    appointment_store.wipe_call_logs()
    return {"ok": True}
