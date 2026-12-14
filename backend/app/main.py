from fastapi import FastAPI

app = FastAPI(title="Fridge temperature monitor")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
