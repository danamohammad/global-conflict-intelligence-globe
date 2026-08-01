"""Entry point: run all collectors once, or on an APScheduler polling loop.

Usage:
    python run.py once      # run every enabled collector one time and exit
    python run.py loop      # run forever on COLLECTOR_POLL_INTERVAL_SECONDS
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "/app/apps/api")

from apscheduler.schedulers.blocking import BlockingScheduler  # noqa: E402

from app.database import SessionLocal  # noqa: E402

from base import CollectorBase  # noqa: E402
from gdelt_collector import GDELTCollector  # noqa: E402
from rss_collector import RSSCollector  # noqa: E402
from stub_collectors import ALL_STUBS  # noqa: E402
from synthetic_collector import SyntheticCollector  # noqa: E402


def _bool_env(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes")


def build_collectors(db) -> list[CollectorBase]:
    collectors: list[CollectorBase] = [
        RSSCollector(db, enabled=_bool_env("COLLECTOR_RSS_ENABLED", True)),
        GDELTCollector(db, enabled=_bool_env("COLLECTOR_GDELT_ENABLED", True)),
        SyntheticCollector(db, enabled=_bool_env("COLLECTOR_SYNTHETIC_ENABLED", True)),
    ]
    for cls in ALL_STUBS:
        collectors.append(cls(db))
    return collectors


def run_once() -> None:
    db = SessionLocal()
    try:
        for collector in build_collectors(db):
            count = collector.run()
            print(f"[collector:{collector.name}] enabled={collector.enabled} stored={count}")
    finally:
        db.close()


def run_loop() -> None:
    interval = int(os.environ.get("COLLECTOR_POLL_INTERVAL_SECONDS", "300"))
    scheduler = BlockingScheduler()
    scheduler.add_job(run_once, "interval", seconds=interval, next_run_time=None)
    print(f"Starting collector loop, interval={interval}s")
    run_once()
    scheduler.start()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"
    if mode == "loop":
        run_loop()
    else:
        run_once()
