import os
import pandas as pd
from sqlalchemy import (
    Table,
    Column,
    MetaData,
    Integer,
    Float,
    String,
    Boolean,
    inspect,
    create_engine,
)
from .connection import get_database_path
from ..services.file_loader import load_file
# Create database engine for current session
def get_engine():
    session_id = os.getenv(
        "SQLPILOT_SESSION_ID"
    )
    database_path = get_database_path(
        session_id
    )
    database_url = (
        f"sqlite:///{database_path}"
    )
    return create_engine(
        database_url,
        connect_args={
            "check_same_thread": False
        },
    )
# Convert pandas data type to SQLAlchemy type
def pandas_to_sqlalchemy_type(dtype):
    if pd.api.types.is_integer_dtype(dtype):
        return Integer
    if pd.api.types.is_float_dtype(dtype):
        return Float
    if pd.api.types.is_bool_dtype(dtype):
        return Boolean
    return String
# Check whether table already exists
def table_exists(
    table_name,
    engine,
):
    inspector = inspect(engine)
    return inspector.has_table(
        table_name
    )
# Create database table from dataframe
def create_table_from_dataframe(
    df,
    table_name,
    engine,
):
    if table_exists(
        table_name,
        engine,
    ):
        metadata = MetaData()
        existing_table = Table(
            table_name,
            metadata,
            autoload_with=engine,
        )
        existing_table.drop(
            engine,
            checkfirst=True,
        )
    metadata = MetaData()
    columns = []
    for column_name in df.columns:
        columns.append(
            Column(
                str(column_name),
                pandas_to_sqlalchemy_type(
                    df[column_name].dtype
                ),
            )
        )
    table = Table(
        table_name,
        metadata,
        *columns,
    )
    metadata.create_all(
        engine
    )
    return table
# Insert dataframe records into table
def insert_dataframe(
    df,
    table,
    engine,
):
    records = df.to_dict(
        orient="records"
    )
    with engine.begin() as connection:
        if records:
            connection.execute(
                table.insert(),
                records,
            )
    return len(records)
# Load file data into database
def load_file_to_database(
    file_path,
    table_name,
):
    engine = get_engine()
    df = load_file(
        file_path
    )
    table = create_table_from_dataframe(
        df,
        table_name,
        engine,
    )
    rows_inserted = insert_dataframe(
        df,
        table,
        engine,
    )
    return {
        "table":
            table_name,
        "rows_inserted":
            rows_inserted,
        "columns":
            list(df.columns),
    }