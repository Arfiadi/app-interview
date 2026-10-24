import hashlib
import hmac
from datetime import datetime, timezone

from sqlalchemy import case
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import settings
from backend.models.db_models import UsageCounterDB


def private_subject_key(kind: str, value: str) -> str:
    digest = hmac.new(
        settings.SECRET_KEY.encode(),
        f"{kind}:{value.strip().lower()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"{kind}:{digest}"


async def consume_usage(
    db: AsyncSession,
    *,
    subject_key: str,
    action: str,
    limit: int,
    units: int = 1,
    window: str,
    commit: bool = True,
    now: datetime | None = None,
) -> bool:
    """Atomically consume a shared fixed-window quota using PostgreSQL/SQLite upsert."""
    if limit < 1 or units < 1:
        raise ValueError("limit and units must be positive")
    if units > limit:
        return False

    current = now or datetime.now(timezone.utc)
    if window == "minute":
        window_start = current.replace(second=0, microsecond=0)
    elif window == "15-minutes":
        window_start = current.replace(minute=current.minute // 15 * 15, second=0, microsecond=0)
    elif window == "day":
        window_start = current.replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        raise ValueError("window must be 'minute', '15-minutes', or 'day'")

    dialect = db.bind.dialect.name
    insert = postgres_insert if dialect == "postgresql" else sqlite_insert if dialect == "sqlite" else None
    if insert is None:
        raise RuntimeError(f"Usage quotas are unsupported for database dialect {dialect}")

    statement = insert(UsageCounterDB).values(
        subject_key=subject_key,
        action=action,
        window_start=window_start,
        used_units=units,
        updated_at=current,
    )
    same_window = UsageCounterDB.window_start == window_start
    next_units = case(
        (same_window, UsageCounterDB.used_units + units),
        else_=units,
    )
    can_consume = case(
        (same_window, UsageCounterDB.used_units + units <= limit),
        else_=units <= limit,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[UsageCounterDB.subject_key, UsageCounterDB.action],
        set_={
            "window_start": window_start,
            "used_units": next_units,
            "updated_at": current,
        },
        where=can_consume,
    ).returning(UsageCounterDB.used_units)

    result = await db.execute(statement)
    allowed = result.scalar_one_or_none() is not None
    if commit:
        await db.commit()
    return allowed
