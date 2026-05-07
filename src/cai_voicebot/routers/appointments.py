from fastapi import APIRouter
from cai_voicebot.services import appointment_store

router = APIRouter(prefix="/api", tags=["appointments"])


@router.get("/appointments")
async def list_appointments() -> list[dict]:
    return [a.model_dump() for a in appointment_store.all_appointments()]
