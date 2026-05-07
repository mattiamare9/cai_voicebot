from fastapi import FastAPI

from cai_voicebot.routers import appointments, vapi_tools

app = FastAPI(title="CAI Voicebot – Comune di Codroipo")

app.include_router(vapi_tools.router)
app.include_router(appointments.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
