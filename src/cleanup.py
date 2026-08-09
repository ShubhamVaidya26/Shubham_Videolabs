import logging
import time
from pathlib import Path

import config

logger = logging.getLogger(__name__)


def _purge_older_than(directory: Path, max_age_days: float):
    if not directory.exists():
        return

    cutoff = time.time() - max_age_days * 86400
    removed = 0
    for path in directory.rglob("*"):
        if path.is_file() and path.stat().st_mtime < cutoff:
            path.unlink()
            removed += 1
    if removed:
        logger.info("Purged %d file(s) older than %.0fd from %s", removed, max_age_days, directory)

    # drop any subdirectories left empty by the purge, deepest first
    for path in sorted((p for p in directory.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(path.iterdir()):
            path.rmdir()


def run():
    _purge_older_than(config.WORK_DIR, config.WORK_MAX_AGE_DAYS)
    _purge_older_than(config.OUTPUT_DIR, config.OUTPUT_MAX_AGE_DAYS)
