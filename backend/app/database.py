from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)


if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""


def ensure_schema_columns(target_engine=engine) -> None:
    """Safely add new columns to existing SQLite tables without dropping data."""
    if not str(target_engine.url).startswith("sqlite"):
        return

    lost_item_migrations = {
        "latitude": "ALTER TABLE lost_items ADD COLUMN latitude FLOAT",
        "longitude": "ALTER TABLE lost_items ADD COLUMN longitude FLOAT",
    }

    found_item_migrations = {
        "latitude": "ALTER TABLE found_items ADD COLUMN latitude FLOAT",
        "longitude": "ALTER TABLE found_items ADD COLUMN longitude FLOAT",
        "live_location_enabled": "ALTER TABLE found_items ADD COLUMN live_location_enabled BOOLEAN NOT NULL DEFAULT 0",
        "live_location_label": "ALTER TABLE found_items ADD COLUMN live_location_label VARCHAR(200)",
        "live_location_updated_at": "ALTER TABLE found_items ADD COLUMN live_location_updated_at DATETIME",
    }

    with target_engine.begin() as conn:
        lost_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(lost_items)")).fetchall()}
        if lost_cols:
            for col_name, ddl in lost_item_migrations.items():
                if col_name not in lost_cols:
                    conn.execute(text(ddl))

        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(found_items)")).fetchall()}
        if not cols:
            return
        for col_name, ddl in found_item_migrations.items():
            if col_name not in cols:
                conn.execute(text(ddl))


def get_db():
    """Yield a transactional SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
