import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import psycopg
from psycopg.rows import dict_row

router = APIRouter()

@router.get("/api/library/index")
def library_index():
    dsn = os.environ.get("EDITORIAL_LIBRARY_DATABASE_URL")
    if not dsn:
        raise HTTPException(503, "Configure EDITORIAL_LIBRARY_DATABASE_URL no terminal com uma credencial Neon somente leitura.")
    try:
        with psycopg.connect(dsn, connect_timeout=10, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY")
                cur.execute("SET LOCAL statement_timeout = 10000")
                cur.execute("SELECT id, title, author, download_url, cover_url FROM public.books ORDER BY title")
                rows = cur.fetchall()
    except psycopg.Error:
        raise HTTPException(503, "Não foi possível consultar a biblioteca. Verifique a conexão e as permissões.")
    return JSONResponse(rows, headers={"Cache-Control": "no-store"})
