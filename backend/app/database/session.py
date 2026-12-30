from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.app.core.config import settings


class Base(DeclarativeBase):
    """Every table class inherits from this, so SQLAlchemy knows the full list of tables."""


# FastAPI may use a session on a different thread from the one that opened it,
# which SQLite refuses unless this check is off.
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def set_sqlite_options(connection, connection_record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")  # reads keep working while an upload is writing
    cursor.execute("PRAGMA foreign_keys=ON")   # SQLite ignores foreign keys unless asked
    cursor.close()


SessionLocal = sessionmaker(bind=engine)


def get_db():
    """For FastAPI's Depends: one session per request, always closed afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_schema():
    """Stop startup if an existing table lacks a column the code expects.

    create_all() only creates missing tables and never changes existing ones.
    Nothing is deleted here: the data may be evidence records.
    """
    inspector = inspect(engine)
    for table in Base.metadata.sorted_tables:
        if not inspector.has_table(table.name):
            continue
        existing = {column["name"] for column in inspector.get_columns(table.name)}
        missing = [column.name for column in table.columns if column.name not in existing]
        if missing:
            raise RuntimeError(
                f"Table '{table.name}' in {settings.database_url} is missing columns {missing}. "
                "The database was left unchanged. Back it up and ask the team before changing it."
            )
