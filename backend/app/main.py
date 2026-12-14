import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError

from app.api import fridges, imports, loggers, settings
from app.domain.parsing import ParseError
from app.storage.imports import AlreadyUploaded
from app.storage.repository import NotFound

BACKEND = Path(__file__).parents[1]
FRONTEND = BACKEND.parent / "frontend" / "dist"


def _error(status: int):
    def handle(request: Request, error: Exception):
        return JSONResponse({"detail": str(error)}, status_code=status)

    return handle


def create_app(db_path: str | Path | None = None, static_dir: Path = FRONTEND) -> FastAPI:
    app = FastAPI(title="Fridge temperature monitor")
    app.state.db_path = db_path or os.environ.get("FRIDGE_DB", BACKEND / "fridge.db")

    app.add_exception_handler(AlreadyUploaded, _error(409))
    app.add_exception_handler(NotFound, _error(404))
    app.add_exception_handler(ParseError, _error(400))
    app.add_exception_handler(ValidationError, _error(422))
    app.add_exception_handler(ValueError, _error(400))

    for module in (imports, fridges, loggers, settings):
        app.include_router(module.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # The built frontend. Any page address returns index.html; React does the rest.
    root = static_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/") or not (root / "index.html").is_file():
            raise HTTPException(404, "Not found")
        wanted = (root / path).resolve()
        inside = wanted.is_relative_to(root) and wanted.is_file()
        return FileResponse(wanted if inside else root / "index.html")

    return app


app = create_app()
