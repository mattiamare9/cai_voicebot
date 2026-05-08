import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cai_voicebot.routers import appointments, vapi_tools


@asynccontextmanager
async def lifespan(app: FastAPI):
    base = os.environ.get("VAPI_SERVER_URL", "<set VAPI_SERVER_URL in .env>")
    print(f"Vapi tool server URL  : {base}/vapi/tools", flush=True)
    print(f"Vapi webhook URL      : {base}/vapi/webhook", flush=True)
    yield


app = FastAPI(title="CAI Voicebot – Comune di Codroipo", lifespan=lifespan)

app.include_router(vapi_tools.router)
app.include_router(appointments.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
