import numpy as np
import psycopg
from psycopg.rows import dict_row
from job_search.config import POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER, QUERIES_DIR
from pgvector.psycopg import register_vector

def connect():
    connect_params = {
        "host": POSTGRES_HOST,
        "port": POSTGRES_PORT,
        "dbname": POSTGRES_DB,
        "user": POSTGRES_USER,
        "password": POSTGRES_PASSWORD
    }
    connection = psycopg.connect(**connect_params)
    register_vector(connection)
    return connection

def _load_query(name: str) -> str:
    return (QUERIES_DIR / name).read_text(encoding="utf-8")


def save_offers(offers: list[tuple[str, str]], embeddings: list) -> None:
    truncate_sql = _load_query("truncate_offers.sql")
    insert_sql = _load_query("insert_offers.sql")

    rows = [
        (source, content, np.array(embedding, dtype=np.float32))
        for (source, content), embedding in zip(offers, embeddings, strict=True)
    ]

    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(truncate_sql)
            cursor.executemany(insert_sql, rows)

def find_nearest(query_embedding, max_distance: float, limit: int) -> list[dict]:
    find_sql = _load_query("find_nearest.sql")
    query_vector = np.array(query_embedding, dtype=np.float32)

    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(find_sql, {"query": query_vector, "max_distance": max_distance, "limit": limit})
            return cursor.fetchall()

def find_by_keywords(query: str, limit: int) -> list[dict]:
    find_sql = _load_query("find_by_keywords.sql")

    with connect() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(find_sql, {"query": query, "limit": limit})
            return cursor.fetchall()
