import os
from langchain_core.tools import tool
from sqlalchemy import create_engine, inspect
from ..database.connection import get_database_path
# Create database engine for current session
def get_engine():
    session_id = os.getenv("SQLPILOT_SESSION_ID")
    database_path = get_database_path(session_id)
    return create_engine(
        f"sqlite:///{database_path}",
        connect_args={
            "check_same_thread": False
        },
    )
# Return schema of current session database
@tool
def get_schema() -> str:
    """
    Return the schema of the current session's database.
    """
    engine = get_engine()
    inspector = inspect(engine)
    schema = []
    for table_name in inspector.get_table_names():
        schema.append(
            f"Table: {table_name}"
        )
        columns = inspector.get_columns(
            table_name
        )
        for column in columns:
            schema.append(
                f"  - {column['name']}: {column['type']}"
            )
    if not schema:
        return "No tables are available in the current session database."
    return "\n".join(schema)