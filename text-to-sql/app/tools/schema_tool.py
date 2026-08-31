from langchain_core.tools import tool
from sqlalchemy import inspect
from ..database.connection import engine
@tool
def get_schema() -> str:
    """
    Database ki saari tables, columns aur data types return karta hai.
    """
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
    return "\n".join(schema)
