"""Entry point for the processing worker.

Usage:
    python run.py once     # process one batch and exit
    python run.py loop     # run forever on PROCESSING_POLL_INTERVAL_SECONDS
"""
from __future__ import annotations

import json
import logging
import os
import sys
import time

sys.path.insert(0, "/app/apps/api")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal  # noqa: E402

from notify import publish  # noqa: E402
from pipeline import run_once  # noqa: E402

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format='{"ts":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":%(message)s}',
)
logger = logging.getLogger("gcig.processing.run")


def process_batch() -> dict:
    db = SessionLocal()
    try:
        summary = run_once(db)
    finally:
        db.close()

    for event_id in summary["events_touched"]:
        publish({"type": "event.upserted", "event_id": event_id})

    logger.info(json.dumps({"stage": "batch_complete", **summary, "events_touched": len(summary["events_touched"])}))
    return summary


def run_loop() -> None:
    interval = int(os.environ.get("PROCESSING_POLL_INTERVAL_SECONDS", "60"))
    logger.info(json.dumps({"stage": "loop_start", "interval_seconds": interval}))
    while True:
        try:
            process_batch()
        except Exception:  # noqa: BLE001 - the loop must survive transient DB errors
            logger.exception("Processing batch failed; retrying next interval")
        time.sleep(interval)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"
    if mode == "loop":
        run_loop()
    else:
        summary = process_batch()
        print(json.dumps(summary, indent=2))
