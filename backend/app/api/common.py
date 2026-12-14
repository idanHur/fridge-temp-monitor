"""Shared by the routes."""

import sqlite3
from collections.abc import Iterator

from fastapi import Request

from app.domain.status import attention_list
from app.storage import repository as repo
from app.storage.db import connect


def database(request: Request) -> Iterator[sqlite3.Connection]:
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


def attention(conn: sqlite3.Connection, overview, now) -> list[dict]:
    """The "Needs attention" list, including readings that no fridge shows."""
    views = {view.id: view for view in overview.fridges}
    listed = []
    if overview.newest:
        statuses = {view.id: view.status for view in overview.fridges}
        for item in attention_list(statuses, newest=overview.newest, now=now):
            view = views.get(item.fridge_id)
            listed.append({
                "fridge_id": item.fridge_id,
                "branch": view.branch if view else None,
                "fridge": view.fridge if view else None,
                "logger": view.logger if view else None,
                "kind": item.issue.kind,
                "start": item.issue.start,
                "end": item.issue.end,
                "value": item.issue.value,
            })
    listed += [
        {"fridge_id": None, "branch": None, "fridge": None, "logger": number,
         "kind": "unassigned", "start": None, "end": None, "value": count}
        for number, count in repo.unassigned_readings(conn).items()
    ]
    return listed
