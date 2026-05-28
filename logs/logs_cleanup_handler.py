# logs_cleanup_handler.py

from fastapi.responses import JSONResponse
from fastapi import status
from psycopg2.extras import DictCursor

from logs.db import connect_db
from schemas.models import LogCleanupResponse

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

async def delete_logs_older_than(days: int):
    """
    Deletes logs older than `days` using Created_at timestamp.
    """

    # ---------- INPUT VALIDATION ----------
    if days <= 0:
        return error_response(
            "Days must be greater than 0",
            status.HTTP_400_BAD_REQUEST,
        )

    delete_query = """
        DELETE FROM logs
        WHERE Created_at < NOW() - INTERVAL %s;
    """

    conn = connect_db()

    try:
        cur = conn.cursor(cursor_factory=DictCursor)
        cur.execute(delete_query, (f"{days} days",))
        deleted_rows = cur.rowcount
        conn.commit()
        cur.close()

        return LogCleanupResponse(
            status=True,
            deleted_rows=deleted_rows,
            message=f"Deleted logs older than {days} days",
        )

    except Exception as e:
        conn.rollback()
        return error_response(
            f"Failed to cleanup logs: {str(e)}",
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    finally:
        conn.close()