import sqlite3
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import Field, NaiveDatetime, TypeAdapter

from app.api.common import attention, database
from app.storage import imports
from app.storage.overview import assess_all

router = APIRouter(prefix="/api/imports")
Database = Annotated[sqlite3.Connection, Depends(database)]
MAX_BYTES = 10 * 1024 * 1024

_UNITS = TypeAdapter(dict[str, Literal["C", "F"]])
_INTERVALS = TypeAdapter(dict[str, Annotated[int, Field(ge=1, le=1440)]])


def _read(file: UploadFile) -> bytes:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "This file is larger than 10 MB.")
    return data


@router.post("/preview")
def preview(db: Database, file: Annotated[UploadFile, File()], logger: Annotated[str | None, Form()] = None):
    return imports.preview_file(db, _read(file), file.filename or "", logger)


@router.post("")
def create(
    db: Database,
    file: Annotated[UploadFile, File()],
    logger: Annotated[str | None, Form()] = None,
    branch: Annotated[str | None, Form()] = None,
    fridge: Annotated[str | None, Form()] = None,
    moved_at: Annotated[NaiveDatetime | None, Form()] = None,
    units: Annotated[str, Form()] = "{}",
    intervals: Annotated[str, Form()] = "{}",
):
    import_id = imports.import_file(
        db, _read(file), file.filename or "upload",
        logger=logger, branch=branch, fridge=fridge, moved_at=moved_at,
        units=_UNITS.validate_json(units), intervals=_INTERVALS.validate_json(intervals),
    )
    record = next(r for r in imports.list_imports(db) if r.id == import_id)
    touched = {(item.branch, item.fridge) for item in record.items}
    found = attention(db, assess_all(db), datetime.now())
    return {
        "import": record,
        "issues": [i for i in found if (i["branch"], i["fridge"]) in touched],
    }


@router.get("")
def history(db: Database):
    return imports.list_imports(db)


@router.delete("/{import_id}")
def delete(db: Database, import_id: int):
    imports.delete_import(db, import_id)
    return {"deleted": import_id}
