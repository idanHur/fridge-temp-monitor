"""Loggers and their move history."""

import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, NaiveDatetime

from app.api.common import database
from app.storage import repository as repo

router = APIRouter(prefix="/api")
Database = Annotated[sqlite3.Connection, Depends(database)]


class LoggerChange(BaseModel):
    unit: Literal["C", "F"] | None = None
    interval_minutes: int | None = Field(None, ge=1, le=1440)


class NewMove(BaseModel):
    branch: str
    fridge: str
    start: NaiveDatetime


class MoveChange(BaseModel):
    branch: str | None = None
    fridge: str | None = None
    start: NaiveDatetime | None = None


@router.get("/loggers")
def loggers(db: Database):
    return repo.list_loggers(db)


@router.put("/loggers/{number}")
def change_logger(db: Database, number: str, change: LoggerChange):
    repo.update_logger(db, number, change.unit, change.interval_minutes)
    return {"updated": number}


@router.get("/loggers/{number}/moves")
def moves(db: Database, number: str):
    return repo.move_history(db, number)


@router.post("/loggers/{number}/moves")
def add_move(db: Database, number: str, move: NewMove):
    repo.add_move(db, number, move.branch, move.fridge, move.start)
    return repo.move_history(db, number)


@router.put("/moves/{move_id}")
def edit_move(db: Database, move_id: int, change: MoveChange):
    repo.edit_move(db, move_id, change.branch, change.fridge, change.start)
    return {"updated": move_id}


@router.delete("/moves/{move_id}")
def delete_move(db: Database, move_id: int):
    repo.delete_move(db, move_id)
    return {"deleted": move_id}
