import os
from datetime import datetime

import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

os.makedirs("logs", exist_ok=True)
log_path = f"logs/request_tracing_{datetime.now():%Y%m%d_%H%M%S}.log"
log_file = open(log_path, "a", encoding="utf-8")

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ],
    logger_factory=structlog.WriteLoggerFactory(file=log_file)
)
logger = structlog.get_logger()


def check_stock():
    logger.info("stock_checked")


def process_payment():
    logger.info("payment_completed")


def save_order():
    logger.info("order_saved")


def process_order(request_id, order_id):
    clear_contextvars()
    bind_contextvars(request_id=request_id, order_id=order_id)
    try:
        logger.info("order_received")
        check_stock()
        process_payment()
        save_order()
        logger.info("order_completed")
    finally:
        clear_contextvars()


process_order("REQ-101", 1001)
process_order("REQ-102", 1002)
log_file.close()
print(f"Logs written to {log_path}")
