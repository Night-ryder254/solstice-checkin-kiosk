from fastapi import FastAPI
from src.webhooks import print_complete

app = FastAPI(title="Solstice Events Check-In Kiosk")
app.include_router(print_complete.router)

@app.get("/health")
def health():
    return {"status": "ok"}
