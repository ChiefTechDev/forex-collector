from __future__ import annotations
from datetime import date, timedelta
from typing import Iterable, Iterator, List, Sequence, TypeVar

T = TypeVar("T")

def daterange(start: date, end: date) -> Iterator[date]:
    """Inclusive range [start, end]."""
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)

def chunked(seq: Sequence[T], size: int) -> Iterator[List[T]]:
    for i in range(0, len(seq), size):
        yield list(seq[i:i+size])
