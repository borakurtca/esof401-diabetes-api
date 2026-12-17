"""Structured JSON logging to stdout.

Every log line is a single JSON object, so Promtail/Loki can parse the
fields (level, path, status, duration_ms ...) and filter on them.
"""
import logging
import os
import sys

from pythonjsonlogger import jsonlogger

SERVICE_NAME = os.getenv("SERVICE_NAME", "diabetes-api")
STUDENT_ID = os.getenv("STUDENT_ID", "CHANGE_ME")
STUDENT_NAME = os.getenv("STUDENT_NAME", "CHANGE_ME")


class ServiceFilter(logging.Filter):
    """Adds the service name and student identity to every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.service = SERVICE_NAME
        record.student_id = STUDENT_ID
        record.student_name = STUDENT_NAME
        return True


def setup_logging() -> logging.Logger:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        jsonlogger.JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={"asctime": "timestamp", "levelname": "level", "name": "logger"},
            reserved_attrs=list(jsonlogger.RESERVED_ATTRS) + ["taskName"],
        )
    )
    handler.addFilter(ServiceFilter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(os.getenv("LOG_LEVEL", "INFO"))

    # Uvicorn prints its own plain-text access log; we write our own JSON one.
    logging.getLogger("uvicorn.access").disabled = True
    return logging.getLogger(SERVICE_NAME)
