from fastapi import FastAPI

app = FastAPI(title="Solstice Events Check-In Kiosk")

@app.get("/health")
def health():
    return {"status": "ok"}
