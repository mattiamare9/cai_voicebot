from pydantic import BaseModel


class Appointment(BaseModel):
    booking_id: str
    office: str
    citizen_name: str
    date: str
    time: str
