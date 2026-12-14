import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.common import database
from app.storage import repository as repo

router = APIRouter(prefix="/api/settings")
Database = Annotated[sqlite3.Connection, Depends(database)]


class SettingsChange(BaseModel):
    limit: float | None = Field(None, ge=-30, le=40)  # °C
    display_unit: Literal["C", "F"] | None = None
    default_interval_minutes: int | None = Field(None, ge=1, le=1440)


@router.get("")
def read(db: Database):
    return repo.settings(db)


@router.put("")
def change(db: Database, changes: SettingsChange):
    return repo.save_settings(db, **changes.model_dump(exclude_none=True))
