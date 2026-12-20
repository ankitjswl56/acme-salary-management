from datetime import datetime, timezone


def utc_now() -> datetime:
    """Current UTC time as a *naive* datetime.

    A drop-in replacement for the deprecated datetime.utcnow(). Kept naive
    deliberately: created_at is stored in a timezone-less SQLite column, and
    returning an aware value would make freshly created records serialize with
    a "+00:00" suffix that records read back from the database don't have.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
