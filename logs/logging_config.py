"""
logging_config.py
-----------------
Centralized logging configuration for the Resume Generator app.
"""

import logging
import os
import sys
from typing import Dict, Any, Union

from psycopg2.extras import Json
from logs.db import connect_db


# ==================================================
# 1. Configure global logging
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("ResumeGenerator")
logger.setLevel(logging.INFO)


# ==================================================
# 2. Silence noisy third-party loggers
# ==================================================

for noisy_logger in [
    "fontTools",
    "fontTools.ttLib",
    "fontTools.subset",
    "fontTools.misc",
    "fontTools.pens",
]:
    logging.getLogger(noisy_logger).setLevel(logging.ERROR)


# ==================================================
# 3. Suppress GLib-GIO / GTK warnings (Windows only)
# ==================================================

if sys.platform.startswith("win"):
    try:
        os.environ["GIO_MODULE_DIR"] = ""
        for gtk_logger in ["gi", "GLib", "Gio"]:
            logging.getLogger(gtk_logger).setLevel(logging.ERROR)

        logger.info("🛠️ GLib-GIO warnings suppressed (Windows environment).")
    except Exception as e:
        logger.warning(f"⚠️ Failed to suppress GLib-GIO warnings: {e}")


# ==================================================
# 4. Suppress Streamlit watchdog warnings
# ==================================================

logging.getLogger("watchdog").setLevel(logging.ERROR)
logging.getLogger("streamlit.watcher.event_based_path_watcher").setLevel(logging.ERROR)


# ==================================================
# 5. CENTRALIZED DB LOGGING HELPERS
# ==================================================

def log_success(
    *,
    uid: int,
    rid: int,
    inputs: Dict[str, Any],
    output: Dict[str, Any],
    type: int,
):
    """
    Logs successful execution to DB.

    type:
      0 = CV Azure
      1 = CV Claude
      2 = CV Download
      3 = ATS
     -1 = System / validation
    """
    _log_to_db(
        uid=uid,
        rid=rid,
        status=200,
        inputs=inputs,
        output=output,
        type=type,
    )


def log_failure(
    *,
    uid: int,
    rid: int,
    status: int,
    inputs: Dict[str, Any],
    error_message: Union[str, list],
    type: int,
):
    """
    Logs validation / runtime failure to DB.

    - If error_message is list → stored as JSON array
    - If error_message is str → stored as JSON string
    """

    if isinstance(error_message, list):
        error_payload = error_message
    else:
        error_payload = str(error_message)

    _log_to_db(
        uid=uid,
        rid=rid,
        status=status,
        inputs=inputs,
        output={"error": error_payload},
        type=type,
    )


def _log_to_db(
    *,
    uid: int,
    rid: int,
    status: int,
    inputs: Dict[str, Any],
    output: Dict[str, Any],
    type: int,
):
    """
    Internal DB logger (never call directly).
    Must NEVER raise.
    """
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO logs (UID, RID, Status, Inputs, Output, Type)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (
                uid,
                rid,
                status,
                Json(inputs),
                Json(output),
                type,
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("❌ Failed to write log entry: %s", e)