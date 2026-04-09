"""SQLite connection and chunked query helpers."""

import sqlite3
from collections.abc import Generator
from pathlib import Path

import pandas as pd


def iter_query(
    db_path: str | Path,
    query: str,
    chunksize: int = 50_000,
) -> Generator[pd.DataFrame, None, None]:
    """Yield successive DataFrame chunks from a SQL query."""
    con = sqlite3.connect(str(db_path))
    try:
        for chunk in pd.read_sql_query(query, con, chunksize=chunksize):
            yield chunk
    finally:
        con.close()


def read_query(db_path: str | Path, query: str, chunksize: int = 50_000) -> pd.DataFrame:
    """Read an entire SQL query into a single DataFrame (chunked internally)."""
    chunks = list(iter_query(db_path, query, chunksize=chunksize))
    if not chunks:
        return pd.DataFrame()
    return pd.concat(chunks, ignore_index=True)
