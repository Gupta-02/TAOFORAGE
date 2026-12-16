"""Durable local authentication limits for the loopback deployment."""
import time

from fastapi import HTTPException
from sqlalchemy import Column, Integer, String, Table, delete, insert, update
from sqlalchemy.exc import IntegrityError

WINDOW_SECONDS = 60


def define_buckets(metadata):
    return Table(
        "auth_rate_buckets", metadata,
        Column("scope", String(32), primary_key=True),
        Column("window", Integer, primary_key=True),
        Column("attempts", Integer, nullable=False),
    )


def consume(engine, table, scope, capacity):
    now = int(time.time())
    window = now // WINDOW_SECONDS
    match = (table.c.scope == scope) & (table.c.window == window)
    with engine.begin() as connection:
        connection.execute(delete(table).where(table.c.window < window - 1))
        try:
            with connection.begin_nested():
                connection.execute(insert(table).values(scope=scope, window=window, attempts=0))
        except IntegrityError:
            pass
        updated = connection.execute(update(table).where(match, table.c.attempts < capacity)
                                     .values(attempts=table.c.attempts + 1)).rowcount
    if updated != 1:
        raise HTTPException(429, "Too many requests. Try again shortly.",
                            headers={"Retry-After": str(WINDOW_SECONDS - now % WINDOW_SECONDS)})
