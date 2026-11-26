from fastapi import FastAPI

from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router

app = FastAPI(title="NetPulse")
app.include_router(devices_router)
app.include_router(alerts_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
