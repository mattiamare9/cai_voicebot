import uuid
from cai_voicebot.models.appointment import Appointment

_store: dict[str, Appointment] = {}


def book(office: str, citizen_name: str, date: str, time: str) -> Appointment:
    booking_id = str(uuid.uuid4())[:8].upper()
    appt = Appointment(
        booking_id=booking_id,
        office=office,
        citizen_name=citizen_name,
        date=date,
        time=time,
    )
    _store[booking_id] = appt
    return appt


def get(booking_id: str) -> Appointment | None:
    return _store.get(booking_id.upper())


def all_appointments() -> list[Appointment]:
    return list(_store.values())
