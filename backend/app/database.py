from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings

settings = get_settings()

is_sqlite = settings.DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)


if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""


def ensure_schema_columns(target_engine=engine) -> None:
    """Safely add new columns to existing SQLite or PostgreSQL tables without dropping data."""
    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())
    dialect = target_engine.dialect.name
    bool_default = "BOOLEAN NOT NULL DEFAULT FALSE" if dialect == "postgresql" else "BOOLEAN NOT NULL DEFAULT 0"
    ts_type = "TIMESTAMP WITH TIME ZONE" if dialect == "postgresql" else "DATETIME"

    migrations = {
        "lost_items": {
            "latitude": "ALTER TABLE lost_items ADD COLUMN latitude FLOAT",
            "longitude": "ALTER TABLE lost_items ADD COLUMN longitude FLOAT",
        },
        "found_items": {
            "latitude": "ALTER TABLE found_items ADD COLUMN latitude FLOAT",
            "longitude": "ALTER TABLE found_items ADD COLUMN longitude FLOAT",
            "live_location_enabled": f"ALTER TABLE found_items ADD COLUMN live_location_enabled {bool_default}",
            "live_location_label": "ALTER TABLE found_items ADD COLUMN live_location_label VARCHAR(200)",
            "live_location_updated_at": f"ALTER TABLE found_items ADD COLUMN live_location_updated_at {ts_type}",
        },
    }

    with target_engine.begin() as conn:
        for table_name, cols_ddl in migrations.items():
            if table_name not in existing_tables:
                continue
            cols = {c["name"] for c in inspector.get_columns(table_name)}
            for col_name, ddl in cols_ddl.items():
                if col_name not in cols:
                    conn.execute(text(ddl))


def get_db():
    """Yield a transactional SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
