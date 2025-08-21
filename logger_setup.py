from __future__ import annotations
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

class TZFormatter(logging.Formatter):
    def __init__(self, fmt: str, tz: str):
        super().__init__(fmt)
        self._tz = ZoneInfo(tz)

    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=self._tz)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S%z")

def configure_logging(level: str, tz: str):
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(TZFormatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s", tz))
    root.handlers.clear()
    root.addHandler(handler)
