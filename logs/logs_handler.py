# logs_handler.py

from fastapi.responses import JSONResponse
from fastapi import status

from schemas.models import LogsResponse, LogRow

from logs.db import connect_db

PAGE_SIZE = 10


# ==================================================
# COMMON ERROR RESPONSE (MANDATORY CONTRACT)
# ==================================================

def error_response(message: str, status_code: int = 400) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "status": False,
            "error": message,
            "data": {},
        },
    )


# ==================================================
# MAIN HANDLER
# ==================================================

async def get_logs_paginated(page: int):
    """
    Returns paginated log entries.
    Latest entries appear first.
    """

    # ---------- INPUT VALIDATION ----------
    if page < 1:
        return error_response(
            "Page must be greater than 0",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    offset = (page - 1) * PAGE_SIZE
    conn = connect_db()

    try:
        cur = conn.cursor()

        # ---------- TOTAL ROW COUNT ----------
        cur.execute("SELECT COUNT(*) FROM logs")
        total_rows = cur.fetchone()[0]

        # ---------- FETCH PAGINATED RESULTS ----------
        query = """
            SELECT UID, RID, Status, Inputs, Output, Type
            FROM logs
            ORDER BY ID DESC
            LIMIT %s OFFSET %s;
        """

        cur.execute(query, (PAGE_SIZE, offset))
        rows = cur.fetchall()

        logs = [
            LogRow(
                uid=row[0],
                rid=row[1],
                status=row[2],
                inputs=row[3],
                output=row[4],
                type=row[5],
            )
            for row in rows
        ]

        cur.close()

        return LogsResponse(
            total_rows=total_rows,
            page=page,
            page_size=PAGE_SIZE,
            logs=logs,
        )

    except Exception as e:
        return error_response(
            f"Failed to fetch logs: {str(e)}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    finally:
        conn.close()