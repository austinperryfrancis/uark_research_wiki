from __future__ import annotations

from datetime import date, datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_today() -> str:
    return date.today().isoformat()


def iso_now() -> str:
    return utc_now().replace(microsecond=0).isoformat()
