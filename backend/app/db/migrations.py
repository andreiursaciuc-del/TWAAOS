from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_sqlite_compat_schema(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    if "events" not in inspector.get_table_names():
        return

    event_columns = {column["name"] for column in inspector.get_columns("events")}
    statements: list[str] = []

    if "registration_url" not in event_columns:
        statements.append("ALTER TABLE events ADD COLUMN registration_url VARCHAR(255)")
    if "is_free_entry" not in event_columns:
        statements.append("ALTER TABLE events ADD COLUMN is_free_entry BOOLEAN NOT NULL DEFAULT 1")

    if not statements:
        return

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
